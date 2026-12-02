from typing import Annotated

from src.config import settings
from src.tools.context import ToolContext
from src.tools.registry import tool


@tool(f'Returns list of websites that fit search query. Each item has title, description(if present) and url.')
async def searxng_search(
    ctx: ToolContext,
    query: Annotated[str, "Search query string."]
):
    response = await ctx.global_client.get(settings.SEARXNG_URL, params={'q': query, 'format': 'json'})
    response.raise_for_status()
    res = response.json()

    if not res['results']: return f'Nothing was found for query: {query}'

    message = [f'### Query: {res['query']}', '## Results:']

    for i, item in enumerate(res['results']):
        message.append(f'# Result {i}:')
        message.append(f'Title: {item['title']}')
        message.append(f'Description: {item['content']}')
        message.append(f'Url: {item['url']}')

    return "\n".join(message)