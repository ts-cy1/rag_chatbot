import asyncio

from chat_service import ChatService


async def main():

    service = ChatService()

    question = input("You: ")

    async for event in service.stream_chat(question):

        if event["type"] == "delta":

            print(
                event["content"],
                end="",
                flush=True
            )

        elif event["type"] == "status":

            print("\n[STATUS]", event)

        elif event["type"] == "reset":

            print("\n[RESET PROVISIONAL TEXT]")

        elif event["type"] == "done":

            print("\n\n[FINAL RESPONSE]")

            print(event["answer"])

            print(
                "\nExecution time:",
                event["execution_time"]
            )


if __name__ == "__main__":

    asyncio.run(main())