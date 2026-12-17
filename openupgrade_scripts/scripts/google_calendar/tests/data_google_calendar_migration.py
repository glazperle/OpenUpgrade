env = locals().get("env")
Settings = env["res.users.settings"].sudo()
admin = env.ref("base.user_admin")
stopped_user = env["res.users"].create(
    {"name": "OU20 Google stopped", "login": "ou20_google_stopped"}
)
# admin synchronizes, the other user stopped the synchronization
Settings._find_or_create_for_user(admin).write(
    {
        "google_calendar_rtoken": "OU20 refresh token",
        "google_calendar_token": "OU20 access token",
        "google_calendar_sync_token": "OU20 admin sync token",
        "google_calendar_cal_id": "primary",
    }
)
Settings._find_or_create_for_user(stopped_user).write(
    {
        "google_calendar_rtoken": "OU20 stopped refresh token",
        "google_calendar_sync_token": "OU20 stopped sync token",
        "google_synchronization_stopped": True,
    }
)
env.cr.commit()
