from flask import Flask, request, jsonify
import requests
import os
import base64
from datetime import datetime

app = Flask(__name__)

# Configuration - CHANGE THESE!
API_TOKEN = "PYPVhfHaFNeFhiqkzPqx5xHaB3CmJ4EH"  # Your token
GROUP_ID = "120363407070882516@g.us"  # Your group ID
ORIGINAL_ICON_PATH = "original_image.jpeg"  # FIXED: Match your actual filename
API_BASE_URL = "https://gate.whapi.cloud"

# Track recent changes to avoid loops
last_change_time = None
COOLDOWN_SECONDS = 10

@app.route('/webhook', methods=['POST'])
def webhook():
    global last_change_time
    
    try:
        data = request.json
        print(f"Received webhook: {data}")
        
        # Check if this is a group update event
        if data.get('event', {}).get('type') == 'groups' and \
           data.get('event', {}).get('event') == 'patch':
            
            # Get group updates
            groups_updates = data.get('groups_updates', [])
            
            for update in groups_updates:
                group_id = update.get('after_update', {}).get('id')
                changes = update.get('changes', [])
                
                # Check if this is our target group and icon was changed
                if group_id == GROUP_ID and 'chat_pic' in changes:
                    print(f"⚠️ Group icon change detected for {group_id}")
                    
                    # Implement cooldown to prevent loops
                    now = datetime.now().timestamp()
                    if last_change_time and (now - last_change_time) < COOLDOWN_SECONDS:
                        print("⏸️ Cooldown active, skipping revert")
                        return jsonify({"status": "cooldown"}), 200
                    
                    last_change_time = now
                    
                    # Revert the icon
                    revert_group_icon(group_id)
        
        return jsonify({"status": "ok"}), 200
    
    except Exception as e:
        print(f"Error processing webhook: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

def revert_group_icon(group_id):
    """Restore the original group icon using base64 encoding"""
    print(f"🔄 Reverting icon for group {group_id}...")
    
    url = f"{API_BASE_URL}/groups/{group_id}/icon?token={API_TOKEN}"
    
    try:
        # Read the image and convert to base64
        with open(ORIGINAL_ICON_PATH, 'rb') as icon_file:
            image_data = icon_file.read()
            base64_image = base64.b64encode(image_data).decode('utf-8')
        
        # Determine the media type based on file extension
        if ORIGINAL_ICON_PATH.lower().endswith(('.jpg', '.jpeg')):
            media_type = 'image/jpeg'
        elif ORIGINAL_ICON_PATH.lower().endswith('.png'):
            media_type = 'image/png'
        else:
            media_type = 'image/jpeg'  # default
        
        # Send as JSON with base64 data
        headers = {
            'Content-Type': 'application/json'
        }
        
        payload = {
            'media': f"data:{media_type};base64,{base64_image}"
        }
        
        response = requests.put(url, json=payload, headers=headers)
        
        if response.status_code == 200:
            print(f"✅ Successfully reverted icon for group {group_id}")
        else:
            print(f"❌ Failed to revert icon: {response.status_code} - {response.text}")
    
    except FileNotFoundError:
        print(f"❌ Error: {ORIGINAL_ICON_PATH} not found!")
    except Exception as e:
        print(f"❌ Error reverting icon: {e}")

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({"status": "running", "group_id": GROUP_ID}), 200

@app.route('/test-revert', methods=['GET'])
def test_revert():
    """Manual test endpoint to trigger icon revert"""
    print("🧪 Manual test triggered")
    revert_group_icon(GROUP_ID)
    return jsonify({"status": "test complete"}), 200

if __name__ == '__main__':
    print("🚀 WhatsApp Icon Guard is starting...")
    print(f"📱 Monitoring group: {GROUP_ID}")
    print(f"🖼️ Original icon: {ORIGINAL_ICON_PATH}")
    print(f"🔑 API Token: {API_TOKEN[:10]}...")
    
    # Verify the original icon exists
    if not os.path.exists(ORIGINAL_ICON_PATH):
        print(f"⚠️ WARNING: {ORIGINAL_ICON_PATH} not found!")
    else:
        file_size = os.path.getsize(ORIGINAL_ICON_PATH) / 1024  # KB
        print(f"✅ Original icon file found ({file_size:.1f} KB)")
    
    print("\n💡 Endpoints:")
    print("   - POST /webhook (receives WhatsApp events)")
    print("   - GET /health (health check)")
    print("   - GET /test-revert (manually test icon revert)")
    print("\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)