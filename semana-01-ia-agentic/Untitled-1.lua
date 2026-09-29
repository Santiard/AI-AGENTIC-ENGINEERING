-- KEYS[1]: user:fatigue:{user_id}
-- ARGV[1]: current_timestamp (in seconds)
-- ARGV[2]: window_size (3600 seconds)
-- ARGV[3]: max_limit (5)

local key = KEYS[1]
local now = tonumber(ARGV[1])
local clearBefore = now - tonumber(ARGV[2])
local limit = tonumber(ARGV[3])

-- 1. Remove entries older than 1 hour
redis.call('ZREMRANGEBYSCORE', key, 0, clearBefore)

-- 2. Count remaining notifications in the window
local current_count = redis.call('ZCARD', key)

-- 3. Enforce limit atomically
if current_count < limit then
    -- Add current notification timestamp
    redis.call('ZADD', key, now, now)
    redis.call('EXPIRE', key, ARGV[2])
    return 1 -- Allowed
else
    return 0 -- Denied (Fatigue limit reached)
end