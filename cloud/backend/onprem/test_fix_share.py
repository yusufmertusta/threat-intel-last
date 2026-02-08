from unittest.mock import MagicMock, patch
import sys
import os

# Add backend directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from backend.onprem.api import router, add_custom_list_item, CustomListItemCreate
from backend.shared.models import CustomList

# Mock dependencies
mock_session = MagicMock()
mock_user = "admin"

# Mock tunnel manager
mock_tunnel_manager = MagicMock()
mock_tunnel_manager._tunnel.is_active = True
mock_tunnel_manager.get_local_bind_port.return_value = 12345

# Mock data
item_data = CustomListItemCreate(
    customer_id="cust1",
    list_type="blacklist",
    ioc_value="1.2.3.4",
    description="Test IP",
    shared_with_cloud=True
)

@patch("backend.onprem.api.tunnel_manager", mock_tunnel_manager)
@patch("backend.onprem.api.requests.post")
@patch("backend.onprem.api.get_session")
@patch("backend.onprem.api.get_current_user")
def test_share_logic(mock_get_user, mock_get_session, mock_post):
    # Setup mocks
    mock_get_session.return_value = mock_session
    mock_get_user.return_value = "admin"
    
    # Call the function
    add_custom_list_item(item_data, current_user="admin", session=mock_session)
    
    # Verify DB add
    mock_session.add.assert_called()
    mock_session.commit.assert_called()
    
    # Verify Cloud Sync
    expected_url = "http://127.0.0.1:12345/ingest/custom-list"
    expected_payload = [{
        "ioc_value": "1.2.3.4",
        "customer_id": "cust1",
        "list_type": "blacklist",
        "description": "Test IP"
    }]
    
    mock_post.assert_called_with(expected_url, json=expected_payload, timeout=5)
    print("Verification Passed: data sent to cloud!")

if __name__ == "__main__":
    test_share_logic()
