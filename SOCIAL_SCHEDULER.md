# Scheduled social publication

Enable XILON_SOCIAL_SCHEDULER=1 only after configuring authorized platforms and confirming API cost conditions. LinkedIn requires XILON_LINKEDIN_AUTHOR, XILON_LINKEDIN_VERSION and XILON_LINKEDIN_TOKEN with suitable posting permissions. No credentials in Git.

Approve a campaign first, then /social-schedule ID linkedin 2027-01-01T12:00:00+01:00. /social-calendar lists jobs and /social-cancel ID cancels pending jobs. Jobs more than 24 hours late are blocked. Ambiguous failures or interrupted executing jobs require reconciliation, never blind retry. Instagram, TikTok and Reddit remain draft-only.
