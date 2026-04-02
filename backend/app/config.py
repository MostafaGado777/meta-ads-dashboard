from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Meta Ads Reporting"
    env: str = "dev"
    log_level: str = "INFO"

    database_url: str = Field(..., alias="DATABASE_URL")
    meta_access_token: str = Field(..., alias="META_ACCESS_TOKEN")
    meta_api_version: str = Field("v20.0", alias="META_API_VERSION")
    meta_ad_account_ids: str = Field(..., alias="META_AD_ACCOUNT_IDS")
    meta_timeout_seconds: int = Field(30, alias="META_TIMEOUT_SECONDS")

    fx_base_url: str = Field("https://api.exchangerate.host", alias="FX_BASE_URL")
    reporting_currency: str = Field("EGP", alias="REPORTING_CURRENCY")

    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    sync_cron: str = Field("15 4 * * *", alias="SYNC_CRON")
    min_creative_spend_egp: float = Field(600.0, alias="MIN_CREATIVE_SPEND_EGP")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def account_ids(self) -> list[str]:
        return [a.strip() for a in self.meta_ad_account_ids.split(",") if a.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
