from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from config import settings
from models import Log
from datetime import datetime
import logging

engine = create_engine(settings.supabase_connection_string)
SessionLocal = sessionmaker(bind=engine)
logger = logging.getLogger(__name__)

def upsert_logs(logs : list[dict]):
    session = SessionLocal()
    try:
        stmt = insert(Log).values(logs)
        stmt = stmt.on_conflict_do_update(
            index_elements=["problem_no"],
            set_={
                "problem_title" : stmt.excluded.problem_title,
                "difficulty_tag" : stmt.excluded.difficulty_tag,
                "status" : stmt.excluded.status,
                "last_synced_date": stmt.excluded.last_synced_date
            }
        )
        session.execute(stmt)
        session.commit()
        return {"Status" : "Succeded",
                "Detail":"Succesfully upserted into DB"}
    except IntegrityError as e:
        session.rollback()
        logger.error(f"Integrity error during upsert: {e}")
        return {"Status":"Failed",
                "Detail":f"Error type: {str(e)}"}
    except OperationalError as e:
        session.rollback()
        logger.error(f"Operational error during upsert: {e}")
        return {"Status":"Failed",
                "Detail" : f"Error type: {str(e)}"}
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Unexpected error duing upsert")
        return {"Status":"Failed",
                "Detail" : f"Error type: {str(e)}"}
        
    finally:
        session.close()

def get_logs_from_db():
    session = SessionLocal()
    try:
        all_logs = session.query(Log).all()
        logs_as_dicts = [
            {
                "sno" : log.sno,
                "problem_title": log.problem_title,
                "problem_no": log.problem_no,
                "difficulty_tag": log.difficulty_tag,
                "status": log.status,
                "topic": log.topic,
                "first_solved_date": log.first_solved_date,
                "last_synced_date": log.last_synced_date
            }
            for log in all_logs
        ]
        return {"Status" : "Succeded",
                "Detail" : "Logs fetched from DB successfully",
                "all_logs_from_db" : logs_as_dicts}

    except OperationalError as e:
            session.rollback()
            logger.error(f"Operational error: {e}")
            return {"Status":"Failed",
                    "Detail" : f"Error type: {str(e)}"}
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Unexpected error: {str(e)}")
        return {"Status":"Failed",
                "Detail" : f"Error type: {str(e)}"}
    finally:
        session.close()

def get_problem_log_with_no(problem_no):
    session = SessionLocal()
    try:
        log = session.query(Log).filter(Log.problem_no == problem_no).first()
        if not log:
            return {"Status" : f"Problem not found",
                    "problem_no" : problem_no}

        problem_data = {"problem_title": log.problem_title,
                        "problem_no": log.problem_no,
                        "difficulty_tag": log.difficulty_tag,
                        "status": log.status,
                        "topic": log.topic,
                        "first_solved_date": log.first_solved_date,
                        "last_synced_date": log.last_synced_date}
        
        return {"Status" : "Succeded",
                "Detail" : "Successfully fethced problem log",
                "problem_log" : problem_data}
    except OperationalError as e:
            session.rollback()
            logger.error(f"Operational error: {e}")
            return {"Status":"Failed",
                    "Detail" : f"Error type: {str(e)}"}
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Unexpected error: {str(e)}")
        return {"Status":"Failed",
                "Detail" : f"Error type: {str(e)}"}
    finally:
        session.close()


def update_problem_status(problem_no, problem_status):
    session = SessionLocal()
    try:
        lc_problem_log = get_problem_log_with_no(problem_no)
        if lc_problem_log["Status"] != "Successfully fetched problem log":
            return lc_problem_log

        problem_data = lc_problem_log["problem_log"]
        problem_data["status"] = problem_status
        problem_data["last_synced_date"] = datetime.now()

        session.merge(Log(**problem_data))
        session.commit()
        return {"Status": "Succeded",
                "Detail" : "Problem status successfully updated",
                "problem_no": problem_no,
                "problem_status": problem_status}
    except OperationalError as e:
            session.rollback()
            logger.error(f"Operational error: {e}")
            return {"Status":"Failed",
                    "Detail" : f"Error type: {str(e)}"}
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Unexpected error: {str(e)}")
        return {"Status":"Failed",
                "Detail" : f"Error type: {str(e)}"}
    finally:
        session.close()

def get_stats_from_db():
    session = SessionLocal()
    try:
        total = 0
        solved = 0
        solving = 0
        marked = 0
        all_logs = session.query(Log).all()
        for log in all_logs:
            if log.status == "Solved":
                solved += 1
            elif log.status == "Solving":
                solving += 1
            elif log.status == "Mark":
                marked += 1
            total+=1

        return {"Status" : "Succeded",
                "Detail" : "Succesfully fetched stats from db logs",
                "Stats" : {
                            "total" : total,
                            "solved" : solved,
                            "solving" : solving,
                            "marked" : marked
                            }
        }
    except OperationalError as e:
            session.rollback()
            logger.error(f"Operational error: {e}")
            return {"Status":"Failed",
                    "Detail" : f"Error type: {str(e)}"}
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Unexpected error: {str(e)}")
        return {"Status":"Failed",
                "Detail" : f"Error type: {str(e)}"}
    finally:
        session.close()