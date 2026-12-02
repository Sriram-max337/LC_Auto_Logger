from datetime import datetime
import time
import requests
from config import settings
from supabase_client import upsert_logs
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)
lc_url = "https://leetcode.com/graphql"  # Fixed endpoint

headers = {
    "Content-Type": "application/json",
    "Referer": "https://leetcode.com",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "x-csrftoken": settings.csrf_token,
}

cookies = {
    "LEETCODE_SESSION": settings.lc_session_cookie,
    "csrftoken": settings.csrf_token,
}

payload = {
    "query": """
        query submissionList($offset: Int!, $limit: Int!) {
            submissionList(offset: $offset, limit: $limit) {
                hasNext
                submissions {
                    title
                    titleSlug
                    statusDisplay
                    timestamp
                    lang
                }
            }
        }
    """,
    "variables": {"offset": 0, "limit": 20},
}

#separate endpoints for both username and cookies based scraping

#Scrape using lc username
def scrape_lc_username():
    payload = {
        "query": """
            query recentAcSubmissions($username: String!, $limit: Int!) {
                recentAcSubmissionList(username: $username, limit: $limit) {
                    title
                    titleSlug
                    timestamp
                }
            }
        """,
        "variables": {"username": settings.lc_username, "limit": 20}
    }
    try:
        resp = requests.post(lc_url, json=payload, headers=headers)
        data = resp.json()
        raw = data["data"]["recentAcSubmissionList"]
        for sub in raw:
            sub["statusDisplay"] = "Accepted"
        return {"Status" : "Succeded",
                "raw_data" : raw}
    except requests.TimeoutError as e:
        logger.error(f"LC request timed out: {str(e)}")
        return {"Status" : "Failed",
                "Detail" : f"Error type: {str(e)}"}
    except requests.ConnectionError as e:
        logger.error(f"LC connection error: {str(e)}")
        return {"Status" : "Failed",
                "Detail" : f"Error type: {str(e)}"}
    except requests.HTTPError as e:
        logger.error(f"LC returned bad status: {str(e)}")
        return {"Status" : "Failed",
                "Detail" : f"HTTP Error: str(e)"}

import requests

def lc_cookie_test():
    payload_test = {
    "query": "query { userStatus { isSignedIn username } }"
        }
    
    try:
        resp = requests.post(lc_url, json=payload_test, cookies=cookies, headers=headers)
        resp.raise_for_status()  
        data = resp.json()
        return {"Status" : "Succeded",
                "Cookie_check":bool(data.get("data", {}).get("userStatus", {}).get("isSignedIn"))}
        
    except requests.TimeoutError as e:
        logger.error(f"LC request timed out: {str(e)}")
        return {"Status" : "Failed",
                "Detail" : f"Error type: {str(e)}"}
    except requests.ConnectionError as e:
        logger.error(f"LC connection error: {str(e)}")
        return {"Status" : "Failed",
                "Detail" : f"Error type: {str(e)}"}
    except requests.HTTPError as e:
        logger.error(f"LC returned bad status: {str(e)}")
        return {"Status" : "Failed",
                "Detail" : f"HTTP Error: str(e)"}

#Scrape using lc cookie
def scrape_lc_cookie() -> list[dict]:
    cookies_working = lc_cookie_test()

    if cookies_working:
        all_submissions = []
        offset = 0
        limit = 20
        try:

            while True:
                payload["variables"] = {"offset": offset, "limit": limit}
                resp = requests.post(lc_url, json=payload, cookies=cookies, headers=headers)
                resp.raise_for_status()

                data = resp.json()["data"]["submissionList"]
                all_submissions.extend(data["submissions"])

                if not data["hasNext"]:
                    break

                offset += limit
                time.sleep(0.5)
            return all_submissions
        except requests.TimeoutError as e:
            logger.error(f"LC request timed out: {str(e)}")
            return {"Status" : "Failed",
                    "Detail" : f"Error type: {str(e)}"}
        except requests.ConnectionError as e:
            logger.error(f"LC connection error: {str(e)}")
            return {"Status" : "Failed",
                    "Detail" : f"Error type: {str(e)}"}
        except requests.HTTPError as e:
            logger.error(f"LC returned bad status: {str(e)}")
            return {"Status" : "Failed",
                    "Detail" : f"HTTP Error: str(e)"}
    return []

def dedupe_submissions(raw_submissions: list[dict]) -> dict:
    deduped = {}
    for sub in raw_submissions:
        slug = sub["titleSlug"]
        ts = int(sub["timestamp"])
        is_accepted = sub["statusDisplay"] == "Accepted"

        if slug not in deduped:
            deduped[slug] = {
                "title": sub["title"],
                "titleSlug": slug,
                "status": "Solved" if is_accepted else "Solving",
                "accepted_timestamps": [ts] if is_accepted else [],
            }
        else:
            if is_accepted:
                deduped[slug]["status"] = "Solved"
                deduped[slug]["accepted_timestamps"].append(ts)

    return deduped

def enrich_with_question_data(slug: str) -> dict:
    q_payload = {
        "query": """
            query questionData($titleSlug: String!) {
                question(titleSlug: $titleSlug) {
                    questionFrontendId
                    difficulty
                    topicTags {
                        name
                    }
                }
            }
        """,
        "variables": {"titleSlug": slug},
    }
    try:
        resp = requests.post(lc_url, json=q_payload, cookies=cookies, headers=headers)
        resp.raise_for_status()
        return resp.json()["data"]["question"]
    except requests.TimeoutError as e:
        logger.error(f"LC request timed out: {str(e)}")
        return {"Status" : "Failed",
                "Detail" : f"Error type: {str(e)}"}
    except requests.ConnectionError as e:
        logger.error(f"LC connection error: {str(e)}")
        return {"Status" : "Failed",
                "Detail" : f"Error type: {str(e)}"}
    except requests.HTTPError as e:
        logger.error(f"LC returned bad status: {str(e)}")
        return {"Status" : "Failed",
                "Detail" : f"HTTP Error: str(e)"}


def build_final_rows(deduped: dict) -> list[dict]:
    rows = []
    total = len(deduped)

    for i, (slug, data) in enumerate(deduped.items(), 1):
        try:
            q = enrich_with_question_data(slug)

            # Calculate first solved date only if there is an accepted submission
            first_solved = (
                datetime.fromtimestamp(min(data["accepted_timestamps"])).isoformat()
                if data["accepted_timestamps"]
                else None
            )

            rows.append({
                "problem_title": data["title"],
                "problem_no": int(q["questionFrontendId"]),  # Ensure int if DB expects integer
                "difficulty_tag": q["difficulty"],
                "status": data["status"],
                "topic": [t["name"] for t in q["topicTags"]],
                "first_solved_date": first_solved,
                "last_synced_date": datetime.now().isoformat(),
            })
            print(f"[{i}/{total}] ok: {slug}")
        except Exception as e:
            print(f"[{i}/{total}] FAILED: {slug} -> {e}")

        time.sleep(0.5)

    return rows