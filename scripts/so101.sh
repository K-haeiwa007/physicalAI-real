#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ENV_FILE="${SO101_ENV_FILE:-$PROJECT_DIR/.env}"
HAS_LOCAL_ENV=false
if [[ -f "$ENV_FILE" ]]; then
  HAS_LOCAL_ENV=true
else
  ENV_FILE="$PROJECT_DIR/.env.example"
fi
# Trusted, lab-owned local environment file (never source a downloaded unknown file).
# shellcheck source=/dev/null
source "$ENV_FILE"

USE_TEMPLATE_CALIBRATION="${USE_TEMPLATE_CALIBRATION:-false}"
if [[ "$USE_TEMPLATE_CALIBRATION" == true ]]; then
  export HF_LEROBOT_CALIBRATION="$PROJECT_DIR/calibration"
elif [[ -n "${HF_LEROBOT_CALIBRATION:-}" ]]; then
  export HF_LEROBOT_CALIBRATION
fi

LEROBOT_DIR="${LEROBOT_DIR:-$HOME/lerobot}"
FOLLOWER_PORT="${FOLLOWER_PORT:-/dev/ttyACM0}"
LEADER_PORT="${LEADER_PORT:-/dev/ttyACM1}"
FOLLOWER_SERIAL="${FOLLOWER_SERIAL:-}"
LEADER_SERIAL="${LEADER_SERIAL:-}"
FOLLOWER_ID="${FOLLOWER_ID:-so101_follower}"
LEADER_ID="${LEADER_ID:-so101_leader}"
DATASET_REPO_ID="${DATASET_REPO_ID:-local/so101-basic-demo}"
DATASET_ROOT="${DATASET_ROOT:-$HOME/so101-datasets/so101-basic-demo}"
RECORD_TASK="${RECORD_TASK:-Move the robot arm}"
RECORD_EPISODES="${RECORD_EPISODES:-1}"
RECORD_SECONDS="${RECORD_SECONDS:-20}"
RESET_SECONDS="${RESET_SECONDS:-10}"
SKIP_MOTOR_CHECK="${SKIP_MOTOR_CHECK:-false}"
WRIST_CAMERA_INDEX="${WRIST_CAMERA_INDEX:-0}"
WRIST_CAMERA_WIDTH="${WRIST_CAMERA_WIDTH:-640}"
WRIST_CAMERA_HEIGHT="${WRIST_CAMERA_HEIGHT:-480}"
WRIST_CAMERA_FPS="${WRIST_CAMERA_FPS:-15}"
POSE_OUTPUT="${POSE_OUTPUT:-$HOME/so101-datasets/poses/basic_pose_presets.json}"
CAMERA_INDEXES="${CAMERA_INDEXES:-0,1,2}"
PEN_CAMERA_INDEX="${PEN_CAMERA_INDEX:-$WRIST_CAMERA_INDEX}"
PEN_CAMERA_ROI="${PEN_CAMERA_ROI:-0,0,$WRIST_CAMERA_WIDTH,$WRIST_CAMERA_HEIGHT}"
PEN_BACKGROUND="${PEN_BACKGROUND:-$HOME/so101-datasets/poses/pen-loading-empty.png}"
PEN_OPEN_POSITION="${PEN_OPEN_POSITION:-}"
PEN_PLACEMENT_PLAN="${PEN_PLACEMENT_PLAN:-}"

usage() {
  cat <<'HELP'
Usage:
  bash scripts/so101.sh check
  bash scripts/so101.sh teleop [--with-wrist-camera] [--execute]
  bash scripts/so101.sh record [--with-wrist-camera] [--episodes N] [--seconds N] [--task TEXT] [--execute]
  bash scripts/so101.sh replay [--episode N] [--execute]
  bash scripts/so101.sh save-pose --name NAME [--seconds N] [--arm-only] [--overwrite] [--execute]
  bash scripts/so101.sh save-follower-pose --name NAME [--arm-only] [--overwrite] [--execute]
  bash scripts/so101.sh save-delta --name NAME [--seconds N] [--arm-only] [--overwrite] [--execute]
  bash scripts/so101.sh play-pose --name NAME [--duration N] [--max-delta N] [--arm-only] [--execute]
  bash scripts/so101.sh cameras [--execute]
  bash scripts/so101.sh diagnose-cameras [--indexes 0,1,2] [--execute]
  bash scripts/so101.sh pen-capture-background [--camera-index N] [--roi x,y,w,h] [--execute]
  bash scripts/so101.sh pen-wait --name WAIT_POSE [--placement-plan FILE] [--open-position 0..100] [--execute]

Safe by default: except 'check', all commands only print a preview unless
--execute is explicitly present. For robot movements, also verify start pose,
work area, calibration, accessible motor power cutoff and nearby people.

Local pose programs live in THIS template's scripts/, not in the research repo.
LeRobot must be installed separately in LEROBOT_DIR.
Bundled calibration requires USE_TEMPLATE_CALIBRATION=true in .env.
Do not use --arm-only unless you intentionally exclude gripper motor 6.
Pen detection uses a saved empty-scene camera ROI and does not start a standing motion.
HELP
}
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
info() { printf '%s\n' "$*"; }
is_nonneg_int() { [[ "$1" =~ ^[0-9]+$ ]]; }
is_pos_int() { [[ "$1" =~ ^[0-9]+$ ]] && (( 10#$1 > 0 )); }
get_device_serial() {
  local port="$1" got=""
  if command -v udevadm >/dev/null 2>&1 && [[ -e "$port" ]]; then
    got="$(udevadm info --query=property --name="$port" 2>/dev/null | sed -n 's/^ID_SERIAL_SHORT=//p' | head -n 1)"
  fi
  printf '%s' "$got"
}
check_device() {
  local role="$1" port="$2" expected="$3" actual=""
  printf '%-9s %s\n' "$role" "$port"
  if [[ ! -e "$port" ]]; then
    warn "$role device does not exist: $port"
    return 1
  fi
  actual="$(get_device_serial "$port")"
  if [[ -n "$actual" ]]; then
    printf '  USB serial: %s\n' "$actual"
    if [[ -n "$expected" && "$actual" != "$expected" ]]; then
      warn "$role serial mismatch: expected $expected, observed $actual"
      return 1
    fi
  else
    warn "$role serial unavailable; check physically or use a stable /dev/serial/by-id path."
  fi
}
check_config() {
  info '=== SO101 configuration ==='
  printf 'LeRobot env: %s\nConfig: %s\n' "$LEROBOT_DIR" "$ENV_FILE"
  printf 'Follower ID: %s\nLeader ID: %s\n' "$FOLLOWER_ID" "$LEADER_ID"
  printf 'Dataset: %s -> %s\nPreset catalog: %s\n' "$DATASET_REPO_ID" "$DATASET_ROOT" "$POSE_OUTPUT"
  if [[ "$USE_TEMPLATE_CALIBRATION" == true ]]; then
    info "Calibration: BUNDLED OPT-IN (only for the original physical arm pair)"
    printf 'Calibration root: %s\n' "$HF_LEROBOT_CALIBRATION"
    if [[ -f "$HF_LEROBOT_CALIBRATION/robots/so_follower/${FOLLOWER_ID}.json" ]]; then
      info 'Follower calibration file: found'
    else
      warn 'Bundled Follower calibration file missing for selected ID'
    fi
    if [[ -f "$HF_LEROBOT_CALIBRATION/teleoperators/so_leader/${LEADER_ID}.json" ]]; then
      info 'Leader calibration file: found'
    else
      warn 'Bundled Leader calibration file missing for selected ID'
    fi
  elif [[ -n "${HF_LEROBOT_CALIBRATION:-}" ]]; then
    printf 'Calibration root: %s (external)\n' "$HF_LEROBOT_CALIBRATION"
  else
    info 'Calibration: default LeRobot path (bundled data NOT selected)'
  fi
  if [[ -d "$LEROBOT_DIR" ]]; then info 'LeRobot directory: OK'; else warn "LeRobot directory missing: $LEROBOT_DIR"; fi
  if command -v uv >/dev/null 2>&1; then info 'uv: OK'; else warn 'uv: not installed'; fi
  if [[ "$FOLLOWER_PORT" == "$LEADER_PORT" ]]; then warn 'Both arms have the same port.'; fi
  check_device follower "$FOLLOWER_PORT" "$FOLLOWER_SERIAL" || true
  check_device leader "$LEADER_PORT" "$LEADER_SERIAL" || true
  info 'Linux tips: ls -l /dev/serial/by-id/ ; lsusb -t'
  info 'No robot commands were sent.'
}
require_ready() {
  local device_scope="$1"
  [[ "$HAS_LOCAL_ENV" == true ]] || fail 'Create and review .env from .env.example first.'
  [[ -d "$LEROBOT_DIR" ]] || fail "LeRobot checkout not found: $LEROBOT_DIR"
  command -v uv >/dev/null 2>&1 || fail 'uv not installed on this PC.'
  [[ "$FOLLOWER_PORT" != "$LEADER_PORT" ]] || fail 'Follower/Leader ports must differ.'
  [[ "$SKIP_MOTOR_CHECK" == true || "$SKIP_MOTOR_CHECK" == false ]] || fail 'SKIP_MOTOR_CHECK must be true or false.'
  [[ "$USE_TEMPLATE_CALIBRATION" == true || "$USE_TEMPLATE_CALIBRATION" == false ]] || fail 'USE_TEMPLATE_CALIBRATION must be true or false.'
  if [[ "$USE_TEMPLATE_CALIBRATION" == true ]]; then
    case "$device_scope" in
      both|follower)
        [[ -f "$HF_LEROBOT_CALIBRATION/robots/so_follower/${FOLLOWER_ID}.json" ]] || fail 'Bundled follower calibration missing for ID.' ;;
    esac
    case "$device_scope" in
      both|leader)
        [[ -f "$HF_LEROBOT_CALIBRATION/teleoperators/so_leader/${LEADER_ID}.json" ]] || fail 'Bundled leader calibration missing for ID.' ;;
    esac
  fi
  case "$device_scope" in
    both|follower) check_device follower "$FOLLOWER_PORT" "$FOLLOWER_SERIAL" || fail 'Follower USB check failed.' ;;
    leader|none) ;;
    *) fail "Invalid device scope: $device_scope" ;;
  esac
  case "$device_scope" in
    both|leader) check_device leader "$LEADER_PORT" "$LEADER_SERIAL" || fail 'Leader USB check failed.' ;;
  esac
}
print_command() {
  printf 'Preview only (no hardware access):\n  cd %q &&' "$LEROBOT_DIR"
  printf ' %q' "$@"
  printf '\nAdd --execute ONLY after verifying hardware and safety.\n'
}
run_command() {
  local execute="$1" device_scope="$2"
  shift 2
  if [[ "$execute" != true ]]; then print_command "$@"; return 0; fi
  require_ready "$device_scope"
  printf 'Executing in %s:\n ' "$LEROBOT_DIR"
  printf ' %q' "$@"
  printf '\n'
  info 'WARNING: Real USB hardware may be accessed and robot torque/motion may start.'
  cd "$LEROBOT_DIR"
  "$@"
}

[[ $# -gt 0 ]] || { usage; exit 1; }
COMMAND="$1"; shift
if [[ "$COMMAND" == help || "$COMMAND" == --help || "$COMMAND" == -h ]]; then usage; exit 0; fi
if [[ "$COMMAND" == check ]]; then
  [[ $# -eq 0 ]] || fail 'check takes no arguments.'
  check_config
  exit 0
fi

EXECUTE=false
WITH_CAMERA=false
ARM_ONLY=false
OVERWRITE=false
EPISODE=0
NAME=''
POSE_SECONDS=3
DURATION=4
MAX_DELTA=12
EPISODES="$RECORD_EPISODES"
REC_SECONDS="$RECORD_SECONDS"
TASK="$RECORD_TASK"
INDEXES="$CAMERA_INDEXES"
OPEN_POSITION="$PEN_OPEN_POSITION"
PEN_INDEX="$PEN_CAMERA_INDEX"
PEN_ROI="$PEN_CAMERA_ROI"
PEN_IMAGE="$PEN_BACKGROUND"
PLACEMENT_PLAN="$PEN_PLACEMENT_PLAN"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --execute) EXECUTE=true; shift ;;
    --with-wrist-camera) WITH_CAMERA=true; shift ;;
    --arm-only) ARM_ONLY=true; shift ;;
    --overwrite) OVERWRITE=true; shift ;;
    --episode|--name|--seconds|--episodes|--task|--duration|--max-delta|--indexes|--open-position|--camera-index|--roi|--background|--placement-plan)
      [[ $# -ge 2 ]] || fail "Missing value after $1"
      case "$1" in
        --episode) EPISODE="$2" ;;
        --name) NAME="$2" ;;
        --seconds) REC_SECONDS="$2"; POSE_SECONDS="$2" ;;
        --episodes) EPISODES="$2" ;;
        --task) TASK="$2" ;;
        --duration) DURATION="$2" ;;
        --max-delta) MAX_DELTA="$2" ;;
        --indexes) INDEXES="$2" ;;
        --open-position) OPEN_POSITION="$2" ;;
        --camera-index) PEN_INDEX="$2" ;;
        --roi) PEN_ROI="$2" ;;
        --background) PEN_IMAGE="$2" ;;
        --placement-plan) PLACEMENT_PLAN="$2" ;;
      esac
      shift 2 ;;
    *) fail "Unknown argument: $1" ;;
  esac
done

if [[ "$COMMAND" != record && "$COMMAND" != teleop && "$WITH_CAMERA" == true ]]; then
  fail '--with-wrist-camera is only supported for teleop and record.'
fi
if [[ "$ARM_ONLY" == true && "$COMMAND" != save-pose && "$COMMAND" != save-follower-pose && "$COMMAND" != save-delta && "$COMMAND" != play-pose ]]; then
  fail '--arm-only is only available for local pose/delta commands; not standard LeRobot record/replay.'
fi
if [[ "$OVERWRITE" == true && "$COMMAND" != save-pose && "$COMMAND" != save-follower-pose && "$COMMAND" != save-delta ]]; then
  fail '--overwrite is only valid when saving a pose or delta.'
fi
if [[ "$COMMAND" == replay ]]; then is_nonneg_int "$EPISODE" || fail 'Episode must be >= 0.'; fi
if [[ "$COMMAND" == record ]]; then
  is_pos_int "$EPISODES" || fail 'Episodes must be positive.'
  is_pos_int "$REC_SECONDS" || fail 'Seconds must be positive.'
fi
if [[ -n "$PLACEMENT_PLAN" && "$COMMAND" != pen-wait ]]; then fail "--placement-plan is only valid for pen-wait."; fi
if [[ "$COMMAND" == pen-wait ]]; then
  [[ "$NAME" =~ ^[A-Za-z][A-Za-z0-9_-]{0,63}$ ]] || fail 'pen-wait requires --name with a saved absolute wait pose.'
  [[ "$OPEN_POSITION" =~ ^[0-9]+([.][0-9]+)?$ ]] || fail 'Set a verified PEN_OPEN_POSITION in .env or pass --open-position (0..100).'
  awk -v value="$OPEN_POSITION" 'BEGIN { exit !(value >= 0 && value <= 100) }' || fail 'Open position must be in 0..100.'
  is_nonneg_int "$PEN_INDEX" || fail 'Pen camera index must be >= 0.'
  [[ -n "$PEN_ROI" && -n "$PEN_IMAGE" ]] || fail 'PEN_CAMERA_ROI and PEN_BACKGROUND must be configured.'
  if [[ -n "$PLACEMENT_PLAN" && "$PLACEMENT_PLAN" != /* ]]; then PLACEMENT_PLAN="$PROJECT_DIR/$PLACEMENT_PLAN"; fi
fi
if [[ "$COMMAND" == save-pose || "$COMMAND" == save-follower-pose || "$COMMAND" == save-delta || "$COMMAND" == play-pose ]]; then
  [[ "$NAME" =~ ^[A-Za-z][A-Za-z0-9_-]{0,63}$ ]] || fail 'Use --name with letters/digits/_/- (first char a letter).'
fi
if [[ "$COMMAND" == save-pose || "$COMMAND" == save-delta ]]; then is_pos_int "$POSE_SECONDS" || fail 'Seconds must be positive.'; fi

ROBOT_ARGS=("--robot.type=so101_follower" "--robot.port=$FOLLOWER_PORT" "--robot.id=$FOLLOWER_ID")
if [[ "$SKIP_MOTOR_CHECK" == true ]]; then ROBOT_ARGS+=("--robot.skip_motor_check=true"); fi
TELEOP_ARGS=("--teleop.type=so101_leader" "--teleop.port=$LEADER_PORT" "--teleop.id=$LEADER_ID")
if [[ "$WITH_CAMERA" == true ]]; then
  is_nonneg_int "$WRIST_CAMERA_INDEX" || fail 'WRIST_CAMERA_INDEX must be >= 0.'
  is_pos_int "$WRIST_CAMERA_WIDTH" || fail 'WRIST_CAMERA_WIDTH must be positive.'
  is_pos_int "$WRIST_CAMERA_HEIGHT" || fail 'WRIST_CAMERA_HEIGHT must be positive.'
  is_pos_int "$WRIST_CAMERA_FPS" || fail 'WRIST_CAMERA_FPS must be positive.'
  ROBOT_ARGS+=("--robot.cameras={wrist: {type: opencv, index_or_path: $WRIST_CAMERA_INDEX, width: $WRIST_CAMERA_WIDTH, height: $WRIST_CAMERA_HEIGHT, fps: $WRIST_CAMERA_FPS}}")
fi
EXTRA_POSE_ARGS=()
if [[ "$SKIP_MOTOR_CHECK" == true ]]; then EXTRA_POSE_ARGS+=(--skip-motor-check); fi
if [[ "$ARM_ONLY" == true ]]; then EXTRA_POSE_ARGS+=(--arm-only); fi
if [[ "$OVERWRITE" == true ]]; then EXTRA_POSE_ARGS+=(--overwrite); fi

case "$COMMAND" in
  teleop)
    run_command "$EXECUTE" both uv run lerobot-teleoperate "${ROBOT_ARGS[@]}" "${TELEOP_ARGS[@]}" --display_data=false
    ;;
  record)
    if [[ "$EXECUTE" == true && -e "$DATASET_ROOT" ]]; then
      fail "Dataset root already exists: $DATASET_ROOT. Change repo ID and root for a new recording."
    fi
    run_command "$EXECUTE" both uv run lerobot-record "${ROBOT_ARGS[@]}" "${TELEOP_ARGS[@]}" \
      "--dataset.repo_id=$DATASET_REPO_ID" "--dataset.root=$DATASET_ROOT" \
      "--dataset.num_episodes=$EPISODES" "--dataset.episode_time_s=$REC_SECONDS" \
      "--dataset.reset_time_s=$RESET_SECONDS" "--dataset.single_task=$TASK" \
      --dataset.push_to_hub=false --display_data=false
    ;;
  replay)
    if [[ "$EXECUTE" == true && ! -d "$DATASET_ROOT" ]]; then fail "Local dataset missing: $DATASET_ROOT"; fi
    run_command "$EXECUTE" follower uv run lerobot-replay "${ROBOT_ARGS[@]}" \
      "--dataset.repo_id=$DATASET_REPO_ID" "--dataset.root=$DATASET_ROOT" "--dataset.episode=$EPISODE"
    ;;
  save-pose)
    run_command "$EXECUTE" both uv run python "$PROJECT_DIR/scripts/record_so101_leader_teleop_pose.py" \
      --primitive-name "$NAME" --leader-port "$LEADER_PORT" --follower-port "$FOLLOWER_PORT" \
      --leader-id "$LEADER_ID" --follower-id "$FOLLOWER_ID" --record-seconds "$POSE_SECONDS" \
      --output "$POSE_OUTPUT" "${EXTRA_POSE_ARGS[@]}" --execute --i-understand-this-will-move-robot
    ;;
  save-follower-pose)
    run_command "$EXECUTE" follower uv run python "$PROJECT_DIR/scripts/record_so101_follower_pose.py" \
      --primitive-name "$NAME" --follower-port "$FOLLOWER_PORT" --follower-id "$FOLLOWER_ID" \
      --output "$POSE_OUTPUT" "${EXTRA_POSE_ARGS[@]}" --execute --i-understand-this-will-move-robot
    ;;
  save-delta)
    run_command "$EXECUTE" leader uv run python "$PROJECT_DIR/scripts/record_so101_leader_primitive.py" \
      --primitive-name "$NAME" --leader-port "$LEADER_PORT" --leader-id "$LEADER_ID" \
      --record-seconds "$POSE_SECONDS" --output "$POSE_OUTPUT" "${EXTRA_POSE_ARGS[@]}" \
      --execute --i-understand-this-will-move-robot
    ;;
  play-pose)
    [[ "$OVERWRITE" == false ]] || fail '--overwrite is not used for play-pose.'
    run_command "$EXECUTE" follower uv run python "$PROJECT_DIR/scripts/move_so101_to_saved_pose.py" \
      --pose-path "$POSE_OUTPUT" --name "$NAME" --follower-port "$FOLLOWER_PORT" \
      --follower-id "$FOLLOWER_ID" --duration "$DURATION" --max-delta "$MAX_DELTA" \
      "${EXTRA_POSE_ARGS[@]}" --execute --i-understand-this-will-move-robot
    ;;
  cameras)
    run_command "$EXECUTE" none uv run python "$PROJECT_DIR/scripts/scan_cameras.py" \
      --max-index 4 --out-dir "$PROJECT_DIR/results/camera_scan" --execute
    ;;
  diagnose-cameras)
    run_command "$EXECUTE" none uv run python "$PROJECT_DIR/scripts/diagnose_so101_opencv_multi_camera.py" \
      --indexes "$INDEXES" --width 320 --height 240 --fps 10 --duration 5 \
      --out-dir "$PROJECT_DIR/results/camera_diagnostics" --execute
    ;;
  pen-capture-background)
    is_nonneg_int "$PEN_INDEX" || fail 'Pen camera index must be >= 0.'
    PEN_CAPTURE_ARGS=()
    if [[ "$EXECUTE" == true ]]; then PEN_CAPTURE_ARGS+=(--execute); fi
    run_command "$EXECUTE" none uv run python "$PROJECT_DIR/scripts/pen_setup_sequence.py" capture-background \
      --camera-index "$PEN_INDEX" --width "$WRIST_CAMERA_WIDTH" --height "$WRIST_CAMERA_HEIGHT" \
      --roi "$PEN_ROI" --background "$PEN_IMAGE" "${PEN_CAPTURE_ARGS[@]}"
    ;;
  pen-wait)
    PEN_SKIP_ARGS=()
    PEN_LIVE_ARGS=()
    PEN_PLAN_ARGS=()
    if [[ "$SKIP_MOTOR_CHECK" == true ]]; then PEN_SKIP_ARGS+=(--skip-motor-check); fi
    if [[ "$EXECUTE" == true ]]; then PEN_LIVE_ARGS+=(--execute --i-understand-this-will-move-robot); fi
    if [[ -n "$PLACEMENT_PLAN" ]]; then PEN_PLAN_ARGS+=(--placement-plan "$PLACEMENT_PLAN"); fi
    run_command "$EXECUTE" follower uv run python "$PROJECT_DIR/scripts/pen_setup_sequence.py" wait-for-pen \
      --pose-path "$POSE_OUTPUT" --name "$NAME" --follower-port "$FOLLOWER_PORT" --follower-id "$FOLLOWER_ID" \
      --open-position "$OPEN_POSITION" --camera-index "$PEN_INDEX" --width "$WRIST_CAMERA_WIDTH" \
      --height "$WRIST_CAMERA_HEIGHT" --roi "$PEN_ROI" --background "$PEN_IMAGE" \
      --duration "$DURATION" --max-arm-delta "$MAX_DELTA" \
      "${PEN_PLAN_ARGS[@]}" "${PEN_SKIP_ARGS[@]}" "${PEN_LIVE_ARGS[@]}"
    ;;
  *) fail "Unknown command: $COMMAND (run --help)" ;;
esac
