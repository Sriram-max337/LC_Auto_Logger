from notion_client import Client
from config import settings

notion = Client(auth=settings.notion_token)


#db = notion.databases.retrieve(database_id=settings.notion_db_id)
# data_source_id = db["data_sources"][0]["id"]
# print(data_source_id)
# print(repr(settings.notion_token))
# print(repr(settings.notion_db_id))
# print(notion.databases.retrieve(database_id=settings.notion_db_id))

def push_to_notion(row : dict):
    notion.pages.create(
        parent={"database_id" : settings.notion_db_id},
        properties={
            "Problem": {"title": [{"text": {"content": row["problem_title"]}}]},
            "Problem No": {"number": int(row["problem_no"])},
            "Difficulty": {"select": {"name": row["difficulty_tag"]}},
            "Status": {"select": {"name": row["status"]}},
            "Topics": {"multi_select": [{"name": t} for t in row["topic"]]},
            "First Solved": {"date": {"start": row["first_solved_date"].isoformat()}},
            "Last Synced": {"date": {"start": row["last_synced_date"].isoformat()}}
        }
    )

def find_existing_page(problem_no : str):
    results = notion.databases.query(
        database_id=settings.notion_db_id,
        filter={"property" : "Problem No",
                "number":{"equals" : int(problem_no)}
                }
    )
    return results["results"][0]["id"] if results["results"] else None

def update_notion_page(page_id : str, row : dict):
    notion.pages.update(
        page_id = page_id,
        properties={
            "Problem": {"title": [{"text": {"content": row["problem_title"]}}]},
            "Difficulty": {"select": {"name": row["difficulty_tag"]}},
            "Status": {"select": {"name": row["status"]}},
            "Topics": {"multi_select": [{"name": t} for t in row["topic"]]},
            "Last Synced": {"date": {"start": row["last_synced_date"].isoformat()}}
            # Problem No and First Solved intentionally left out — shouldn't change on update
        }
    )

def sync_row_to_notion(row : dict):
    existing_id = find_existing_page(row["problem_no"])
    if existing_id:
        update_notion_page(existing_id, row)
    else:
        push_to_notion(row)

