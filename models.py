from sqlalchemy import Column, Enum, String, Integer, ARRAY,Boolean, Date, TIMESTAMP, ForeignKey, text
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class Log(Base):
    __tablename__ = "logs"
    sno = Column(Integer, primary_key=True, autoincrement=True)
    problem_title = Column(String)
    problem_no = Column(String, unique=True)
    difficulty_tag = Column(Enum("Easy","Medium","Hard", name="difficulty_tag_enum"))
    status = Column(Enum("Solved","Solving","Mark", name="problem_status_enum"))
    topic = Column(ARRAY(String))
    first_solved_date = Column(TIMESTAMP(timezone=True))
    last_synced_date = Column(TIMESTAMP(timezone=True))