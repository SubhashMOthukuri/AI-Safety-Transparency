from time import time

# Sliding window size in seconds
WINDOW = 60  # seconds
# Max allowed requests within window
MAX_REQS = 60
# In-memory buckets; consider moving to Redis for multi-instance deployments
user_bucket = {}


def too_many(user_id: str) -> bool:
    """Return True if the caller exceeds MAX_REQS within WINDOW seconds.

    Args:
        user_id: Logical key to count against (user id, org id, or fallback to IP)
    """
    now = time()
    window = user_bucket.setdefault(user_id, [])
    # Drop timestamps outside the window
    window[:] = [t for t in window if now - t < WINDOW]
    # Record this request
    window.append(now)
    # Trip if over limit
    return len(window) > MAX_REQS
