import sys
import os
# Add project root to path
sys.path.append(os.getcwd())

from backend.shared.models import User, CustomList, ListType
from backend.cloud.api import add_cloud_custom_list_item, CloudCustomListItemCreate
from sqlmodel import Session, create_engine, select

# Mock dependencies
class MockSession:
    def add(self, obj):
        print(f"Adding object: {obj}")
    def commit(self):
        print("Committing logic")
    def refresh(self, obj):
        print("Refreshing logic")
        obj.id = 1
    def exec(self, statement):
        print(f"Executing statement: {statement}")
        return self

# Mock User
mock_user = User(username="test_user", hashed_password="pw", role="cloud_admin")
# Ensure customer_id is None to replicate 'test_admin' case
mock_user.customer_id = None 

# Mock Data
item_data = CloudCustomListItemCreate(ioc_value="localhost", list_type="blacklist", description="debug")
session = MockSession()

print("Running add_cloud_custom_list_item...")
try:
    result = add_cloud_custom_list_item(item_data, current_user=mock_user, session=session)
    print("Success:", result)
except Exception as e:
    import traceback
    traceback.print_exc()
