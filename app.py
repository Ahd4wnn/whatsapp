from flask import Flask, request, jsonify
import requests
import os
import base64
from datetime import datetime

app = Flask(__name__)

# Configuration - CHANGE THESE!
API_TOKEN = "PYPVhfHaFNeFhiqkzPqx5xHaB3CmJ4EH"  # Your token
GROUP_ID = "120363407070882516@g.us"  # Your group ID
ORIGINAL_ICON_PATH = "original_image.jpeg"  # Match your actual filename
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
                    
                    # Check if I'm an admin
                    participants = update.get('after_update', {}).get('participants', [])
                    my_rank = check_my_admin_status(participants)
                    print(f"📋 My rank in group: {my_rank}")
                    
                    if my_rank not in ['admin', 'creator']:
                        print(f"❌ Cannot revert: I'm not an admin (rank: {my_rank})")
                        print(f"💡 Make your Whapi.Cloud number an admin in the group!")
                        return jsonify({"status": "not_admin"}), 200
                    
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

def check_my_admin_status(participants):
    """Check if connected number is admin in the group"""
    try:
        # Get my phone number from Whapi.Cloud
        url = f"{API_BASE_URL}/settings?token={API_TOKEN}"
        response = requests.get(url)
        if response.status_code == 200:
            settings = response.json()
            my_number = settings.get('me', {}).get('id', '').replace('@s.whatsapp.net', '')
            
            # Find my rank in participants
            for participant in participants:
                if participant.get('id') == my_number:
                    return participant.get('rank', 'unknown')
            
            return 'not_in_group'
        return 'unknown'
    except Exception as e:
        print(f"Error checking admin status: {e}")
        return 'error'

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
        elif response.status_code == 403:
            print(f"❌ Permission denied: You're not an admin in this group!")
            print(f"💡 Make your Whapi.Cloud number an admin in WhatsApp")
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

@app.route('/check-admin', methods=['GET'])
def check_admin():
    """Check if we're admin in the group"""
    try:
        url = f"{API_BASE_URL}/groups/{GROUP_ID}?token={API_TOKEN}"
        response = requests.get(url)
        
        if response.status_code == 200:
            group_data = response.json()
            participants = group_data.get('participants', [])
            
            # Get my number
            settings_url = f"{API_BASE_URL}/settings?token={API_TOKEN}"
            settings_response = requests.get(settings_url)
            my_number = settings_response.json().get('me', {}).get('id', '').replace('@s.whatsapp.net', '')
            
            # Find my rank
            my_rank = 'not_found'
            for participant in participants:
                if participant.get('id') == my_number:
                    my_rank = participant.get('rank', 'unknown')
                    break
            
            return jsonify({
                "my_number": my_number,
                "my_rank": my_rank,
                "is_admin": my_rank in ['admin', 'creator'],
                "participants": participants
            }), 200
        else:
            return jsonify({"error": response.text}), response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500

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
    print("   - GET /check-admin (check if you're admin in the group)")
    print("\n")
    
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)