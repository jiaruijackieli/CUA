#!/usr/bin/env bash
# Prepare / start one host of a pointer run split over several g7e.2xlarge hosts (infra/.pointer_hosts.json).
# Usage: infra/pointer_host.sh push|prewarm|run HOST
#   push    back up the host's ~/research, then copy local research/ (no results), the task lists and
#           OSWorld/.env over tar+ssh (macOS openrsync skipped multi-source copies), and install parallel-web
#   prewarm read the model, venvs and vLLM cache once: a volume made from a snapshot loads lazily (~8 MB/s)
#   run     4 h hard-stop timer, then run_closure_shard.sh POLICIES=pointer on the host's slice of the tasks in
#           tmux 'pointer' (log ~/pointer-run.log), as experiment EXP-HOST
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
CMD=$1 HOST=$2
CONF="$ROOT/infra/.pointer_hosts.json"
IP=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['hosts'][sys.argv[2]]['ip'])" "$CONF" "$HOST")
EXP=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['experiment'])" "$CONF")
SSH=(ssh -i "$HOME/.ssh/osworld-host.pem" -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new "ubuntu@$IP")
MODEL="Qwen3.8-27B Qwen/Qwen3.8-27B 1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0 8"
case $CMD in
  push)
    "${SSH[@]}" "tar czf ~/research-backup-$(date -u +%Y%m%d%H%M)-pre-$EXP.tgz --exclude=__pycache__ research"
    COPYFILE_DISABLE=1 tar czf - -C "$ROOT" --exclude=__pycache__ --exclude='._*' --exclude=.pytest_cache \
      --exclude=research/testing_results --exclude=research/sim_results research \
      OSWorld/evaluation_examples/pilot_multi30.json OSWorld/evaluation_examples/test_all.json \
      OSWorld/evaluation_examples/test_nogdrive.json OSWorld/evaluation_examples/test_small.json OSWorld/.env |
      "${SSH[@]}" "tar xzf - -C ~"
    "${SSH[@]}" "cd ~/OSWorld && ~/.local/bin/uv pip install -q parallel-web==1.3.7 && .venv/bin/python -c 'import parallel'"
    ;;
  prewarm)
    "${SSH[@]}" 'cd ~ && D=".cache/huggingface/hub/models--Qwen--Qwen3.8-27B OSWorld/.venv baseline-serving .cache/vllm"
      find $D -type f -size +64M -printf "%s %p\n" | while read -r s p; do
        for ((i = 0; i < (s + 268435455) / 268435456; i++)); do echo "$i $p"; done; done |
        xargs -P 64 -n 2 sh -c '\''dd if="$1" of=/dev/null bs=4M skip=$(($0 * 64)) count=64 status=none'\''
      find $D -type f -size -65M -print0 | xargs -0 -P 64 -n 200 cat > /dev/null; echo prewarmed'
    ;;
  run)
    TASKS=$(python3 -c "import json,sys; print(' '.join(json.load(open(sys.argv[1]))['hosts'][sys.argv[2]]['tasks']))" "$CONF" "$HOST")
    "${SSH[@]}" "sudo systemd-run --unit pointer30-hard-stop --on-active=4h /usr/sbin/shutdown -h now &&
      tmux new -d -s pointer \"TASKS='$TASKS' POLICIES=pointer bash ~/research/scripts/run_closure_shard.sh $EXP-$HOST '$MODEL' > ~/pointer-run.log 2>&1\""
    ;;
  *) echo "unknown command $CMD" >&2; exit 2 ;;
esac
