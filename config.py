from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    supabase_url : str
    supabase_key : str
    supabase_connection_string : str
    proj_ref : str
    lc_session_cookie : str
    lc_username : str
    csrf_token : str
    notion_token : str
    notion_db_id : str

    class Config:
        env_file = ".env"

settings = Settings()