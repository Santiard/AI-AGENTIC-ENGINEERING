from flask import Flask, request, redirect, jsonify
import time
import string
import random

app = Flask(__name__)

# Data stores
url_db = {}          # short_code -> long_url
counter = 100000     # Base counter for short code generation
ip_requests = {}     # ip -> list of timestamps

# Base62 conversion helper
BASE62 = string.digits + string.ascii_lowercase + string.ascii_uppercase

def encode_base62(num):
    if num == 0:
        return BASE62[0]
    arr = []
    base = len(BASE62)
    while num:
        num, rem = divmod(num, base)
        arr.append(BASE62[rem])
    arr.reverse()
    return ''.join(arr)

def is_rate_limited(ip_address, max_requests=5, window_seconds=60):
    """
    Sliding window rate limiter per IP address.
    """
    now = time.time()
    timestamps = ip_requests.get(ip_address, [])
    
    # Filter out timestamps older than the 60-second window
    valid_timestamps = [ts for ts in timestamps if now - ts < window_seconds]
    
    if len(valid_timestamps) >= max_requests:
        return True
    
    valid_timestamps.append(now)
    ip_requests[ip_address] = valid_timestamps
    return False

@app.route('/shorten', methods=['POST'])
def shorten_url():
    client_ip = request.remote_addr
    
    # Rate limiting check
    if is_rate_limited(client_ip, max_requests=5, window_seconds=60):
        return jsonify({
            "error": "Too Many Requests",
            "message": "Rate limit exceeded. Maximum 5 requests per minute allowed."
        }), 429
    
    data = request.get_json() or {}
    long_url = data.get('long_url')
    
    if not long_url:
        return jsonify({"error": "Missing 'long_url' parameter"}), 400
    
    global counter
    counter += 1
    short_code = encode_base62(counter)
    
    url_db[short_code] = long_url
    
    return jsonify({
        "short_code": short_code,
        "short_url": f"{request.host_url}{short_code}",
        "long_url": long_url
    }), 201

@app.route('/<short_code>', methods=['GET'])
def redirect_url(short_code):
    long_url = url_db.get(short_code)
    if long_url:
        return redirect(long_url, code=302)
    return jsonify({"error": "URL not found"}), 404

if __name__ == '__main__':
    app.run(port=5000, debug=True)