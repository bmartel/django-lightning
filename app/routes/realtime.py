import asyncio
import json
import time

from django_bolt import BoltAPI, StreamingResponse

# Example streams are short and bounded so a connection cannot be held open
# indefinitely. Real streams should also be authenticated and send keep-alives.
SSE_TICKS = 10


def register_realtime_routes(api: BoltAPI):
    @api.get(
        "/api/events/sse",
        tags=["Realtime"],
        summary="Server-Sent Events (SSE) stream",
    )
    async def sse_events():
        async def event_generator():
            for tick in range(1, SSE_TICKS + 1):
                await asyncio.sleep(1)
                data = json.dumps(
                    {"event_id": tick, "timestamp": time.time(), "message": f"Tick {tick}"}
                )
                yield f"id: {tick}\ndata: {data}\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            # Tell proxies and browsers not to buffer or cache the stream.
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @api.get(
        "/api/stream/text",
        tags=["Realtime"],
        summary="Chunked text stream response",
    )
    async def stream_text():
        async def text_chunks():
            for word in ("Streaming", "responses", "arrive", "chunk", "by", "chunk."):
                await asyncio.sleep(0.3)
                yield f"{word} "

        return StreamingResponse(text_chunks(), media_type="text/plain")
