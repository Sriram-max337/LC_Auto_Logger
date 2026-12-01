from pydantic import BaseModel

class StatusUpdate(BaseModel):
    problem_status : str
