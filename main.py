from fastapi import FastAPI, HTTPException, Depends
import requests
from config import settings
from schemas import StatusUpdate
import uvicorn
from LC_Scraper import scrape_lc_cookie,scrape_lc_username, dedupe_submissions, enrich_with_question_data, build_final_rows, lc_cookie_test
from supabase_client import upsert_logs, get_logs_from_db, get_problem_log_with_no, update_problem_status, get_stats_from_db
from Notion_Client_file import sync_row_to_notion
from logging_config import setup_logging

app = FastAPI(title="LC problems logger")
setup_logging()

def run_scrape_and_build(submissons):
    deduped_data = dedupe_submissions(submissons)
    final_rows = build_final_rows(deduped_data)
    return final_rows

@app.get("/health")
def health_check():
    return {"Status" : "Running..."}

@app.post("/lc-scrape_with_username")
def lc_scrape_with_username():
    submissions = scrape_lc_username()
    if submissions["Status"] != "Failed":
        final_submission_data = run_scrape_and_build(submissions)
        return {"Status" : "Data from LC scraped succesfully with username",
                "all_submissions_logs" : final_submission_data,
                "total_logs" : len(final_submission_data)}
    else:
        raise HTTPException(status_code=500, detail=submissions["Detail"])
    

@app.post("/lc-scrape_with_cookie")
def lc_scrape_with_cookie():
    submissons = scrape_lc_cookie()
    if submissons["Status"] != "Failed":
        final_submissons_data = run_scrape_and_build(submissons)
        return {"Status" : "Data from LC scraped succesfully with cookies",
                "all submissions logs" : final_submissons_data,
                "total_logs" : len(final_submissons_data)}
    else:
        raise HTTPException(status_code=500, detail=submissons["Detail"])

@app.post("/db-push")
def db_push():
    final_rows = run_scrape_and_build(scrape_lc_cookie())
    res = upsert_logs(final_rows)

    if res["Status"] == "Failed":
        raise HTTPException(status_code=500, detail=res["Detail"])
    return res

@app.post("/db-push_with_lc_username_scraping")
def db_push_with_username_scraping():
    submissons = scrape_lc_username()
    if submissons["Status"] != "Failed":
        final_submisson_data = run_scrape_and_build(submissons["raw_data"])
        upsert_logs(final_submisson_data)
        return {"Status" : "Data scraped with LC username succesfully pushed into db",
                "all_submissions_logs" : final_submisson_data,
                "total_logs" : len(final_submisson_data)}
    else:
        raise HTTPException(status_code=500, detail=submissons["Detail"])

@app.post("/lc-cookies_test")
def test_lc_cookies():
    resp = lc_cookie_test()
    if resp["Status"] != "Failed":
        return {"Status" : resp["Status"],
                "Cookie_working" : resp["Cookie_check"]}
    else:
        raise HTTPException(status_code=500, detail=resp["Detail"])
    
@app.post("/db-push_with_lc_username_scraping")
def db_push_with_cookie_scraping():
    submissons = scrape_lc_cookie()
    if submissons["Status"] != "Failed":
        final_submisson_data = run_scrape_and_build(submissons)
        upsert_logs(final_submisson_data)
        return {"Status" : "Data scraped with LC username succesfully pushed into db",
                "all_submissions_logs" : final_submisson_data,
                "total_logs" : len(final_submisson_data)}
    else:
        raise HTTPException(status_code=500, detail=submissons["Detail"])
    
@app.post("/notion-push")
def notion_push():
    try:
        db_logs = get_logs_from_db()
        if db_logs["Status"] != "Failed":
            for row in db_logs["all_logs_from_db"]:
                sync_row_to_notion(row)
            return {"Status" : "DB Logs pushed to notion succesfully",
                    "total_logs" : len(db_logs["all_logs_from_db"])}
        else:
            return {"Status" : db_logs["Status"],
                    "Error" : db_logs["Error"]}
    except Exception as e:
        return {"Status" : "Failed",
            "Error" : str(e)}

@app.post("/all-sync")
def all_sync():
    pass

@app.get("/get-problem_log_from_db/{problem_no}")
def get_problem_log(problem_no : str):
    res = get_problem_log_with_no(problem_no)
    if res["Status"] == "Failed":
        raise HTTPException(status_code=500, detail=res["Detail"])
    if res["Status"] == "Problem not found":
        raise HTTPException(status_code=404, detail=f"{res["Status"]}: {res["problem_no"]}")
    return {"Status" : res["Status"],
            "Detail" : res["Detail"],
            "problem_log" : res["problem_log"]}

@app.get("/get-all_logs_from_db")
def get_all_logs_from_db():
    res = get_logs_from_db()
    if res["Status"] == "Failed":
        raise HTTPException(status_code=500, detail=res["Detail"])
    return res

@app.patch("/update-status/{problem_no}")
def update_status(problem_no : str, status_update = StatusUpdate):
    
    res = update_problem_status(problem_no, status_update.problem_status)
    if res["Status"] == "Failed":
            raise HTTPException(status_code=500, detail=res["Detail"])
    if res["Status"] == "Problem not found":
        raise HTTPException(status_code=404, detail=f"{res["Status"]}: {res["problem_no"]}")
    return res
    
    
@app.get("/get-stats")
def get_stats():
    res = get_stats_from_db()
    if res["Status"] == "Failed":
        raise HTTPException(status_code=500, detail=res["Detail"])
    return res
    
if __name__ == "__main__":
    uvicorn.run("main:app", reload=True, port=8000)