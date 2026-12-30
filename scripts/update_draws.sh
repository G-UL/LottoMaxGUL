#!/usr/bin/env bash
#
# Update the Lotto Max draws: runs `manage.py update_draws` in the web container
# (download the newest dataset, import, validate, delete old versions).
# See docs/DATA.md, "Scheduled update".
#
#   scripts/update_draws.sh               update now (any machine)
#   scripts/update_draws.sh --scheduled   for cron: only runs where .env has
#                                         SCHEDULED_UPDATE=on (the server)
#
# Output goes to the terminal and to logs/update.log. The exit code is the
# command's: 0 when the update worked, not 0 when it failed.

set -u

# cron starts with an almost empty PATH; docker is in one of these. Added at the
# end, so a docker found on the existing PATH still comes first.
export PATH="${PATH}:/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin"

# Work from the project folder (this script lives in scripts/).
cd "$(dirname "$0")/.." || exit 1

LOG_DIR="logs"
LOG_FILE="${LOG_DIR}/update.log"
# mkdir either creates the folder or fails, in one step: a simple lock.
LOCK_DIR="${LOG_DIR}/update.lock"


log()
{
	printf "%s %s\n" "$(date "+%Y-%m-%d %H:%M:%S %Z")" "$*" | tee -a "${LOG_FILE}"
}


# The value of a setting in .env ("" when it is not there), without quotes.
env_setting()
{
	grep -E "^$1=" .env 2>/dev/null | tail -n 1 | cut -d "=" -f 2- | tr -d "\"' \r"
}


mkdir -p "${LOG_DIR}"

case "${1:-}" in
	"")
		;;

	--scheduled)
		if [ "$(env_setting SCHEDULED_UPDATE)" != "on" ]
		then
			log "Scheduled update is off on this machine (set SCHEDULED_UPDATE=on in .env to enable)."
			exit 0
		fi
		;;

	*)
		echo "Usage: $0 [--scheduled]" >&2
		exit 2
		;;
esac

if ! mkdir "${LOCK_DIR}" 2>/dev/null
then
	log "Another update is still running (${LOCK_DIR} exists). If none is, delete that folder."
	exit 1
fi

trap 'rmdir "${LOCK_DIR}"' EXIT

log "Update started."
# -T: no terminal (cron has none). PIPESTATUS[0] is the command's exit code, not tee's.
docker compose run --rm -T web python manage.py update_draws 2>&1 | tee -a "${LOG_FILE}"
status=${PIPESTATUS[0]}
if [ "${status}" -eq 0 ]
then
	log "Done."
else
	log "Update FAILED (exit code ${status}). See the lines above."
fi

exit "${status}"
