# API rate limits and 429 errors

The API allows 600 requests per minute per API key on standard plans and 3,000 on
business plans. When you exceed the limit the API returns HTTP 429 with a
Retry-After header indicating how many seconds to wait. Implement exponential
backoff and honour Retry-After to stay within limits. Batch endpoints count as a
single request. If you consistently need a higher limit, contact sales about a
business plan or a custom quota.
