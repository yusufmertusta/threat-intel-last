

from sqlmodel import Session, select, create_engine, SQLModel
from backend.shared.models import CustomList, AggregatedIOC, ListType, IOCType
from backend.cloud.api import ingest_custom_list
from datetime import datetime
import json

# Setup in-memory DB for testing logic
from backend.cloud import database
database.engine = create_engine("sqlite:///:memory:")
SQLModel.metadata.create_all(database.engine)

def test_ingest_custom_list_no_ioc_creation():
    with Session(database.engine) as session:
        # data to ingest
        ingest_data = [{
            "ioc_value": "1.2.3.4",
            "customer_id": "TEST-CUST",
            "list_type": "blacklist",
            "description": "Test bad IP"
        }]

        # Call the function
        result = ingest_custom_list(ingest_data, session=session)
        
        # Verify CustomList entry exists
        cl_entry = session.exec(select(CustomList).where(CustomList.ioc_value == "1.2.3.4")).first()
        assert cl_entry is not None
        assert cl_entry.customer_id == "TEST-CUST"

        # Verify AggregatedIOC entry does NOT exist
        ioc_entry = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == "1.2.3.4")).first()
        
        # Before fix: This assertion would fail if the code adds it
        # After fix: This assertion should pass
        if ioc_entry:
            print(f"FAIL: AggregatedIOC found for {ioc_entry.ioc_value}")
        else:
            print("SUCCESS: No AggregatedIOC found")
            
        assert ioc_entry is None, "AggregatedIOC should not be created for Custom List items"

if __name__ == "__main__":
    try:
        test_ingest_custom_list_no_ioc_creation()
        print("Test Passed!")
    except AssertionError as e:
        print(f"Test Failed: {e}")
    except Exception as e:
        print(f"An error occurred: {e}")
