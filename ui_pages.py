from nicegui import ui
import requests

API_BASE = "http://localhost:8000"

@ui.page("/")
def dashboard():
    ui.page_title("LC AUTO LOGGER")
    ui.label("LC AUTO LOGGER").classes("text-2xl font-bold")
    stats_container = ui.row()

    def refresh_status():
        stats_container.clear()
        resp = requests.get(f"{API_BASE}/get-stats").json(
        )
        with stats_container:
            ui.label(f"Total: {resp["Stats"].get("total",0)}")
            ui.label(f"Solved : {resp["Stats"].get("solved",0)}")
            ui.label(f"Solving: {resp["Stats"].get("solving",0)}")
            ui.label(f"Marked: {resp["Stats"].get("marked",0)}")

    refresh_status()

    def trigger_sync():
        ui.notify("Syncing...", type="info")
        resp = requests.post(f"{API_BASE}/sync").json()
        ui.notify(resp.get("Status","Done"), type="positive")
        refresh_status()

    ui.button("Sync Now", on_click=trigger_sync)

    def db_push_with_lc_username_scraping():
        ui.notify("Pushing data...", type="info")
        resp = requests.post(f"{API_BASE}/db-push_with_lc_username_scraping")
        ui.notify(resp.get("Status","Done"), type="positive")
        ui.notify(resp.get("total_logs"), type="info")

    ui.button("DB Push with LC username scraping",on_click=db_push_with_lc_username_scraping)

    def db_push_with_lc_cookie_scraping():
            ui.notify("Pushing data...", type="info")
            resp = requests.post(f"{API_BASE}")
            ui.notify(resp.get("Status","Done"), type="positive")
            ui.notify(resp.get("total_logs"), type="info")
    
    ui.button("DB Push with LC username scraping",on_click=db_push_with_lc_cookie_scraping)

    def db_to_notion_sync():
        ui.notify("Syncing data to Notion...", type="info")
        resp = requests.post(f"{API_BASE}/notion-push")
        ui.notify(resp["Status"], type="positive")
        ui.notify(resp["total_logs"], type="info")

    ui.button("Notion Sync", on_click=db_to_notion_sync)
    
    problem_no_input = ui.input("Problem no")
    result_label = ui.label()
    status_select = ui.select(["Solved","Solving","Mark"], label="New Status")

    def search_problem():
        resp = requests.get(f"{API_BASE}/get-problem_log_from_db/{problem_no_input.value}").json()
        if resp["Status"].startswith("Successfully"):
            data = resp["problem_log"]
            result_label.text = f"{data["problem_title"]} - current status: {data["status"]}"
            status_select.value = data["status"]
        else:
            result_label.text = resp["Status"]

    def update_status():
        resp = requests.patch(f"{API_BASE}/update-status{problem_no_input.value}",
                              json={"problem_status":status_select.value}).json()
        ui.notify(resp.get("Status","Done"))
        search_problem()

    ui.button("Search", on_click=search_problem)
    ui.button("Update Status", on_click=update_status)

    logs_table = ui.table(columns=[
        {"name": "problem_title", "label": "Title", "field": "problem_title"},
        {"name": "problem_no", "label": "No.", "field": "problem_no"},
        {"name": "difficulty_tag", "label": "Difficulty", "field": "difficulty_tag"},
        {"name": "status", "label": "Status", "field": "status"},
        {"name": "last_synced_date", "label": "Last Synced", "field": "last_synced_date"},
    ], rows=[])

    def refresh_table():
        resp = requests.get(f"{API_BASE}/get-all_logs_from_db").json()
        rows = resp.get("all_logs_from_db",[])
        rows.sort(key = lambda r: r["last_synced_date"], reverse=True)
        logs_table.rows = rows
        logs_table.update()

    refresh_table()

ui.run()