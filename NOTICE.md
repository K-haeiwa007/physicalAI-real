# Attribution / origin

This repository includes independent, reduced implementations of workflows
originally developed and used in the `so101-grounding-dino-grasp` research project:

https://github.com/k-uryu224/so101-grounding-dino-grasp/tree/grounding-dino-linux

Related upstream robotics implementation: Hugging Face LeRobot
https://github.com/huggingface/lerobot

Both the repository referenced above and Hugging Face LeRobot use Apache License 2.0.
The locally included helper scripts draw on the command interfaces, action names,
JSON catalog structure, position capture, trajectory interpolation and camera
troubleshooting workflows from the research project; they are NOT verbatim
copies of its large `lerobot.research` modules.

The surrounding LeRobot library is NOT vendored. It must be installed separately.
See `docs/10_source_mapping.md` for a per-file feature origin map.

The author of the adapted template code should preserve this attribution and
check the licensing of any additional imported code before redistribution.
