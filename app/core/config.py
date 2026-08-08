from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./umoya.db"

    # "mock" runs the whole demo with no keys. "sandbox" hits the real MoMo sandbox.
    momo_mode: str = "mock"

    momo_base_url: str = "https://sandbox.momodeveloper.mtn.com"
    momo_target_environment: str = "sandbox"
    momo_currency: str = "EUR"  # sandbox uses EUR; production would be ZAR

    momo_collections_subscription_key: str = ""
    momo_collections_api_user: str = ""
    momo_collections_api_key: str = ""

    momo_disbursements_subscription_key: str = ""
    momo_disbursements_api_user: str = ""
    momo_disbursements_api_key: str = ""


settings = Settings()
