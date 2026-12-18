// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setOverwriteOutput(true);
Config.setPixelFormat("yuv420p");
Config.setCodec("h264");
Config.setCrf(18);
