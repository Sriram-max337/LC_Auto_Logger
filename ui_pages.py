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
            ui.label(f"Total: {resp["Stats"]["total"]}")
            ui.label(f"Solved : {resp["Stats"]["solved"]}")
            ui.label(f"Solving: {resp["Stats"]["solving"]}")
            ui.label(f"Marked: {resp["Stats"]["marked"]}")

    refresh_status()

    def trigger_sync():
        try:
            ui.notify("Syncing...", type="info")
            resp = requests.post(f"{API_BASE}/get-stats")
            resp.raise_for_status()
            ui.notify("Sync complete", type="positive")
            refresh_status()
            refresh_table()
        except requests.HTTPError as e:
            ui.notify(f"Sync failed: {e}", type="negative")
        except requests.RequestException as e:
            ui.notify(f"Connection error: {e}", type="positive")

    ui.button("Sync Now", on_click=trigger_sync)

    def db_push_with_lc_username_scraping():
        try:
            resp = requests.post(f"{API_BASE}/db-push_with_lc_username_scraping")
            resp.raise_for_status()
            ui.notify("Pushing data...", type="info")
            ui.notify(resp["total_logs"], type="info")
        except requests.HTTPError as e:
            ui.notify(f"DB push failed: {e}", type="negative")
        except requests.RequestException as e:
            ui.notify(f"Connection error: {e}", type="negative")

    ui.button("DB Push with LC username scraping",on_click=db_push_with_lc_username_scraping)

    def db_push_with_lc_cookie_scraping():
        try:
            resp = requests.post(f"{API_BASE}/db-push_with_lc_cookie_scraping")
            resp.raise_for_status()
            ui.notify("Pushing data...", type="info")
            ui.notify(resp["total_logs"], type="info")
        except requests.HTTPError as e:
            ui.notify(f"DB push failed: {e}", type="negative")
        except requests.RequestException as e:
            ui.notify(f"Connection error: {e}", type="negative")
    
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
        try:
            resp = requests.get(f"{API_BASE}/get-problem_log_from_db/{problem_no_input.value}").json()
            resp.raise_for_status()
            data = resp.json()["problem_log"]
            result_label.text = f"{data["problem_title"]} - current status: {data["status"]}"
            status_select.value = data["status"]
        except requests.HTTPError as e:
            if resp.status_code == 404:
                result_label.text = f"Problem not found: {problem_no_input}"
            else:
                ui.notify(f"Error: {e}", type="negative")
        except requests.RequestException:
            ui.notify(f"Connection error: {e}", type="negative")
            
    def update_status():
        try:
            resp = requests.patch(f"{API_BASE}/update-status{problem_no_input.value}",
                              json={"problem_status":status_select.value}).json()
            resp.raise_for_status()
            ui.notify("Status Updated",type="positive")
            search_problem()
        except requests.HTTPError as e:
            ui.notify(f"Update failed: {e}", type="negative")
        except requests.RequestException as e:
            ui.notify(f"Connection error: {e}", type="negative")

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
        try:
            resp = requests.get(f"{API_BASE}/get-all_logs_from_db")
            resp.raise_for_status()
            rows = resp.json()["all_logs_from_db"]
            rows.sort(key = lambda r: r["last_synced_date"], reverse=True)
            logs_table.rows = rows
            logs_table.update()
        except requests.HTTPError as e:
            ui.notify(f"Refresh failed: {e}", type="negative")
        except requests.RequestException as e:
            ui.notify(f"Connection error: {e}", type="negative")
    refresh_table()

ui.run()