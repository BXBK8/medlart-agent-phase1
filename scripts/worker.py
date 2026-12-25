import asyncio
import logging
from sqlalchemy import select, update
from medlart_agent_phase1.database import AsyncSessionLocal
from medlart_agent_phase1.models import Job

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

async def process_job(job_id: int, payload: str):
    """Mock job processing logic."""
    logging.info(f"Processing job {job_id} with payload: {payload[:50]}...")
    # TODO: Integrate AI provider here in future steps
    await asyncio.sleep(1)  # Simulate processing time
    return "completed"

async def worker_loop():
    logging.info("Queue worker started. Polling for pending jobs...")
    while True:
        async with AsyncSessionLocal() as db:
            # Fetch one pending job
            result = await db.execute(
                select(Job).where(Job.status == "pending").order_by(Job.created_at.asc()).limit(1)
            )
            job = result.scalar_one_or_none()

            if job:
                logging.info(f"Found pending job {job.id}")
                try:
                    # Update status to processing
                    await db.execute(
                        update(Job).where(Job.id == job.id).values(status="processing")
                    )
                    await db.commit()

                    # Process the job
                    result_status = await process_job(job.id, job.payload or "")

                    # Update status to completed
                    await db.execute(
                        update(Job).where(Job.id == job.id).values(status=result_status)
                    )
                    await db.commit()
                    logging.info(f"Job {job.id} completed successfully.")
                except Exception as e:
                    logging.error(f"Error processing job {job.id}: {e}")
                    await db.execute(
                        update(Job).where(Job.id == job.id).values(
                            status="failed",
                            retry_count=Job.retry_count + 1
                        )
                    )
                    await db.commit()
            else:
                # No jobs, wait before polling again
                await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(worker_loop())
