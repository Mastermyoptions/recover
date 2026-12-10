import time
from .config import get_settings
from .db import SessionLocal
from .services import seed_chains
from .indexer import claim_job, enqueue_job, run_job
from .models import Chain, IndexJob

def run():
    s=get_settings()
    while True:
        db=SessionLocal()
        try:
            seed_chains(db)
            for c in db.query(Chain).filter_by(enabled=True).all():
                # keep one queued scan per chain; persistent queue survives worker restarts
                exists=db.query(IndexJob).filter_by(chain_id=c.chain_id,job_type='scan',status='queued').first()
                if not exists: enqueue_job(db,c.chain_id)
            job=claim_job(db)
            if job:
                try: run_job(db,job)
                except Exception: pass
        finally: db.close()
        time.sleep(s.index_interval_seconds)
if __name__=='__main__': run()
