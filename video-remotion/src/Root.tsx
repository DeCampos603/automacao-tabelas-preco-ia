// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { Composition } from "remotion";
import { NovoAmbientePitch } from "./Composition";
import { FPS, HEIGHT, TOTAL_FRAMES, WIDTH } from "./timeline";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="NovoAmbientePitch"
      component={NovoAmbientePitch}
      durationInFrames={TOTAL_FRAMES}
      fps={FPS}
      width={WIDTH}
      height={HEIGHT}
    />
  );
};
