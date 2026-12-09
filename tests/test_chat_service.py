import asyncio

from chat_service import ChatService


async def main():

    service = ChatService()

    response = await service.chat(
        "Find all documents owned by Rahul."
    )

    print(response)


if __name__ == "__main__":
    asyncio.run(main())