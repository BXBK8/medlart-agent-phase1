import asyncio
import logging

from sqlalchemy import select, update

from medlart_agent_phase1.database import AsyncSessionLocal
from medlart_agent_phase1.models import Job
from medlart_agent_phase1.processor import process_inbound_message

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

async def worker_loop():
    logging.info("Queue worker started. Polling for pending jobs...")
    while True:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Job).where(Job.status == "pending").order_by(Job.created_at.asc()).limit(1)
            )
            job = result.scalar_one_or_none()

            if job:
                logging.info(f"Found pending job {job.id}")
                try:
                    await db.execute(
                        update(Job).where(Job.id == job.id).values(status="processing")
                    )
                    await db.commit()

                    if job.job_type == "process_inbound_message":
                        response_text = await process_inbound_message(job.payload or "")
                        logging.info(f"AI Response for job {job.id}: {response_text[:50]}...")
                        # TODO: In a real system, send this response back via WhatsApp API here

                    await db.execute(
                        update(Job).where(Job.id == job.id).values(status="completed")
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
                await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(worker_loop())
