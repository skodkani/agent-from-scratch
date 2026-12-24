import asyncio
import time


def get_logs(pod_name: str, delay: int):
    print(f"Starting: {pod_name}")

    time.sleep(delay)

    print(f"Completed: {pod_name}")

    return f"Logs for {pod_name}"


async def main():
    start = time.perf_counter()

    # TODO: Use asyncio.to_thread() to create
    # two awaitable operations.
    auth_service = asyncio.to_thread(get_logs, "auth-service", 10)
    book_service = asyncio.to_thread(get_logs, "booking-service", 5)

    # TODO: Execute both using asyncio.gather().
    result = await asyncio.gather(auth_service , book_service)
    # TODO: Print the results.

    print(result)

    elapsed = time.perf_counter() - start
    print(f"Total time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())