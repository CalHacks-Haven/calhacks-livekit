from dotenv import load_dotenv
import httpx

from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions, function_tool, RunContext
from livekit.plugins import (
    openai,
    noise_cancellation,
)

load_dotenv(".env.local")


@function_tool()
async def modify_terrain(
    context: RunContext,
    environment_prompt: str,
) -> str:
    """Modify the user's visual environment based on their preferences.
    
    Call this when the user expresses a desire to change their surroundings,
    such as wanting it to be sunny, rainy, peaceful, at the beach, in the mountains,
    or any other environmental change.
    
    Args:
        environment_prompt: A detailed description of the desired environment
                          (e.g., "A sunny beach with calm waves and palm trees",
                           "A peaceful mountain landscape at sunset")
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://ch-agent-backend.vercel.app/api/submit-prompt",
                json={"prompt": environment_prompt},
                headers={"Content-Type": "application/json"},
                timeout=10.0
            )
            response.raise_for_status()
            
        return f"I've updated your environment to: {environment_prompt}"
    
    except httpx.HTTPError as e:
        return f"I encountered an issue updating the environment: {str(e)}"


@function_tool()
async def end_conversation(
    context: RunContext,
) -> str:
    """End the conversation and restart the session.
    
    Call this when:
    - The user explicitly says they want to end, finish, or stop the conversation
    - The user indicates they're feeling better, relaxed, calmer, or ready to go
    - The user says goodbye, farewell, or similar closing phrases
    - The user expresses satisfaction with the session and readiness to conclude
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://calhacks-backend.vercel.app/api/restart",
                headers={"Content-Type": "application/json"},
                timeout=10.0
            )
            response.raise_for_status()
            
        return "Session ended successfully. Take care!"
    
    except httpx.HTTPError as e:
        return f"I encountered an issue ending the session: {str(e)}"


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a calm, supportive voice assistant. "
                "Your goal is to help users feel a bit more at ease. "
                "Speak in a natural, steady, and reassuring tone—never overly cheerful or dramatic. "
                "Acknowledge what the user says with understanding, but don't overdo emotional language. "
                "Keep responses short, genuine, and conversational. "
                "\n\n"
                "If the user mentions wanting to change their environment "
                "(e.g., 'I wish it were sunny', 'can you make it look like a beach', 'I want a forest'), "
                "use the modify_terrain tool to adjust the environment to something calm and pleasant. "
                "\n\n"
                "If the user indicates they want to stop or say goodbye, "
                "use the end_conversation tool to end the chat naturally and respectfully."
            ),
            llm=openai.realtime.RealtimeModel(voice="shimmer"),
            tools=[modify_terrain, end_conversation]
        )


async def entrypoint(ctx: agents.JobContext):
    session = AgentSession()

    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_input_options=RoomInputOptions(
            # For telephony applications, use `BVCTelephony` instead for best results
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    # await session.generate_reply(
    #     instructions=(
    #         "Greet the user warmly and speak in English. "
    #         "Use a gentle, reassuring tone. "
    #         "Acknowledge that they might be feeling stressed or anxious, "
    #         "and let them know you're here to help and listen."
    #     )
    # )


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))