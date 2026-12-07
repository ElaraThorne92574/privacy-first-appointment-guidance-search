# Search appointment guidance without leaking care details

```bash
export INFRAI_API_KEY="your-key"
python load_appointment_guidance.py
```

The default demo embeds the sample guidance and query, then ranks the results in memory. It creates no persistent resources.

To index for the HTTP service, explicitly run `python load_appointment_guidance.py --persist`, then `uvicorn health_search.service:app --reload`. This creates and fills `INFRAI_COLLECTION` (default: `appointment-guidance`). To clean up, send `DELETE /v1/vector/collection/delete` with a JSON body containing `collection` and your bearer authorization header.

Then send the request a maintainer is likely to inspect first:

```bash
curl --request POST http://127.0.0.1:8000/search \
  --header 'Content-Type: application/json' \
  --data '{"query":"How do I prepare for my video visit?","channel":"sms","top_k":3}'
```

The response contains ranked appointment guidance and a neutral SMS notice:

```json
{
  "hits": [{"content_id":"telehealth-setup","title":"Telehealth preparation","workflow":"telehealth","score":0.94}],
  "notification":"You have a new care-team update. Sign in to view it.",
  "contains_appointment_detail":false
}
```

Infrai supplies embeddings and vector search under one API: the same `INFRAI_API_KEY` and OpenAI-compatible `base_url` are used for both. This keeps the semantic boundary on one credential when the workflow grows beyond retrieval.

## Install and verify

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

The focused test submits `How do I prepare for my video visit?` on the `sms` channel. It expects the telehealth match to remain available to the service while the outward notification contains no appointment detail. Run exactly `pytest -q` to verify that decision locally.

## Decision record: one retrieval path, two disclosure levels

Status: accepted.

Appointment instructions are embedded during indexing. At query time the service embeds the caller's text, sends that numeric vector to `/v1/vector/query`, and translates matches into typed results. The notification is derived separately: authenticated portal messages may include the matched title; SMS and email only tell the patient to sign in.

This split is deliberate. Search relevance and disclosure policy change for different reasons. Keeping the channel decision in `AppointmentSearch` makes it deterministic, reviewable, and independent of vector scores.

Options considered:

- A hosted vector product such as Pinecone or Weaviate plus a separate embedding account. Familiar components, but two credentials and two service boundaries for this small workflow.
- Keyword matching in the service database. Operationally compact, but paraphrases such as “video visit” and “telehealth” require synonym maintenance.
- Infrai embeddings plus vector query. Chosen because indexing and retrieval share the same key and base URL while the service still sends an explicit vector to the search endpoint.

## Privacy boundary

The sample records contain reusable operational guidance, not patient names, appointment times, diagnoses, or contact details. Keep patient-specific authorization and records in the clinical system of record. Search metadata should remain non-identifying.

The real gotcha is channel context: a relevant result is not automatically safe notification text. This service returns detailed matches to its trusted caller but constructs a neutral message for SMS and email. The caller remains responsible for authenticating portal access and delivering the returned notification through its approved channel.

## API rejection behavior

The vector client decodes the Infrai envelope before interpreting HTTP status. Structured 4xx rejections become `InfraiError` and the FastAPI boundary preserves client-status responses; other upstream responses map to 502. Rate limits honor `Retry-After` when present and otherwise use exponential backoff. Collection creation and vector upsert carry stable idempotency keys.

## Repository map

- `load_appointment_guidance.py` previews search in memory, or creates and fills the vector collection with `--persist`.
- `health_search/search_client.py` holds the compact embeddings and vector client.
- `health_search/appointment_search.py` owns the patient-safe notification decision.
- `health_search/service.py` defines the typed request and response models.
- `tests/test_appointment_search.py` fixes the disclosure rule at the business boundary.

## License

MIT

## Before this ships: Privacy First Appointment Guidance Search

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Privacy First Appointment Guidance Search.

**Account & key**

**Privacy First Appointment Guidance Search:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Privacy First Appointment Guidance Search: AI calls & cost**
- **Privacy First Appointment Guidance Search:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Privacy First Appointment Guidance Search:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
