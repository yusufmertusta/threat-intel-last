from sqlmodel import Session, select, create_engine
from backend.cloud.database import engine
from backend.shared.models import AggregatedIOC
import json

def inspect_ioc(ioc_value):
    with Session(engine) as session:
        statement = select(AggregatedIOC).where(AggregatedIOC.ioc_value == ioc_value)
        results = session.exec(statement).all()
        for ioc in results:
            print(f"ID: {ioc.id}, Value: {ioc.ioc_value}")
            print(f"Sources Raw: {ioc.sources}")
            try:
                sources = json.loads(ioc.sources)
                print(f"Sources Parsed: {json.dumps(sources, indent=2)}")
            except:
                print("Sources not valid JSON")

if __name__ == "__main__":
    inspect_ioc("20.65.194.133")
