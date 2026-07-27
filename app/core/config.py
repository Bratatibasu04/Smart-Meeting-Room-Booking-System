"""Application configuration settings."""


class Settings:
    """Central configuration for the Meeting Room Booking System."""

    APP_NAME: str = "Smart Meeting Room Booking System"
    APP_VERSION: str = "1.0.0"
    DATABASE_URL: str = "sqlite:///./meeting_rooms.db"

    # Office hours (24-hour format)
    OFFICE_START_HOUR: int = 9    # 9:00 AM
    OFFICE_END_HOUR: int = 18     # 6:00 PM

    # Scheduler configuration
    CLEANUP_HOUR: int = 6                       # Daily cleanup at 6:00 AM
    AUTO_RELEASE_INTERVAL_MINUTES: int = 1      # Release ended meetings every 1 min


settings = Settings()
