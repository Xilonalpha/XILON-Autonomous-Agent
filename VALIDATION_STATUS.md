# Release validation status

The deployment scripts are included in the offline unittest suite through bash syntax checks. These checks do not execute systemd or alter the server. Full Python suite results must be obtained from the push-triggered Actions run or the isolated candidate validation script. The connector's pull-request-only workflow lookup returned no runs; this is not evidence of success or failure. Do not activate until tests pass. External service permissions and live operation remain unverified.
