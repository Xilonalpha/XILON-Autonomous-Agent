# Retry budget

AI unavailability during CI repair now has a separate persistent counter, exponential delay capped at six hours and an eight-failure terminal limit. Successful dispatch resets the AI counter; the existing three repair attempts remain unchanged. Unexpected AI failure after leaving enabled state requires reconciliation. Existing databases migrate on initialization. No automatic reset of terminal limits.
