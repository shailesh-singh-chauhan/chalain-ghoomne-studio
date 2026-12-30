# Pilot media fetch

This workflow downloads original Wikimedia image files on a GitHub-hosted runner because the local authoring runtime may not have outbound network access.

## Run it

1. Open **Actions** in the repository.
2. Select **Pilot media fetch**.
3. Choose **Run workflow**.
4. Keep the pilot folder as `ajmer-pushkar-01`.
5. Open the completed run and download the artifact named `ajmer-pushkar-01-licensed-media-candidates`.

No image files are committed to Git. The artifact expires after 14 days; download and retain it if needed.

## Safety and rights controls

- Only HTTPS originals hosted on `upload.wikimedia.org` are accepted.
- Redirects to other hosts are rejected.
- Only JPEG, PNG and WebP with matching file signatures are accepted.
- Each file is capped at 20 MB and receives a SHA-256 digest.
- Creator, source page, original URL, license and license URL are retained in `download-manifest.json`.
- A successful download is **not** a final visual, factual, privacy, or licensing approval. Review each image and comply with the listed license, including attribution and share-alike obligations where applicable.
- No audio, TTS, music, animation, rendering, approval or publishing is performed by this workflow.

## Failure behavior

The workflow retains per-asset errors in the manifest and succeeds if at least one candidate downloads. If none download, the job fails. Inspect the log and manifest; do not mark the pilot produced or QA-passed merely because this workflow succeeded.
