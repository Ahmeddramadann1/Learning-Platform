# Live deployment and CI/CD

Prepared for a university demo, not production storage of real student records.
The standard-library HTTP server is intended for a small educational project.
Use dummy accounts and course content and keep the service within the free quota.

## Railway configuration

- Import **Ahmeddramadann1/Learning-Platform** after the deployment PR has been reviewed.
- For the initial preview, select the deployment branch, not an unprepared main branch.
- Attach a persistent volume at `/data`. Railway provides the mount path and the
  server uses `learning.db` in that volume. Do not upload a local student database.
- Set `APP_DEPLOYMENT=1` (also set by the Dockerfile). Leave `PORT` to Railway.
- Optionally set `APP_SEED_DEMO=1` **before the first start** to populate three sample
  courses and a sample Python assessment. This runs only for a new database.
- Keep a single replica for the SQLite database and process-local login sessions.
  A server restart requires login again, but saved course data is persistent.
- Use the generated HTTPS domain. Check `/health` and try register, login,
  enrollment, progress, quiz and logout with a test account.
- The service must not run without the volume. A startup error is preferable to
  accidentally creating a temporary database.

## GitHub Actions

The existing test jobs run on branch pushes and PRs; the new deployment job runs
only on main after both jobs succeed and a service ID has been configured.

1. In GitHub Settings > Environments, create the `production` environment.
2. In Railway, create a project token scoped to the intended environment.
3. Save the token as the GitHub environment secret `RAILWAY_TOKEN`.
4. Set the repository variable `RAILWAY_SERVICE_ID` to the exact service ID.
5. Disable Railway's independent GitHub autodeploy to avoid double deployments.
6. Run the main workflow after merging or from workflow_dispatch on main.
7. Verify Railway deployment status and the HTTPS site. The CLI CI flag streams
   build logs; a successful build alone is not proof of service health.

Never commit tokens or passwords. Do not enter them into chat. Update README with
the verified live URL only after testing. A cloud deployment must not be marked
complete merely because the workflow or integration is configured.

## Local checks

```sh
python -m unittest discover -v
node test_course_ui.js
node tests/test_courses.js
node tests/test_ui.js
```
