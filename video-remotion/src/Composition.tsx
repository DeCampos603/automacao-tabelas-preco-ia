// Copyright (c) 2026 Alexandre de Campos. All Rights Reserved.
// Licensed exclusively for technical evaluation. See LICENSE for details.

import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import { TransitionSeries, springTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";

import { SCENES, TRANSITION_FRAMES } from "./timeline";
import { Scene01Gancho } from "./scenes/Scene01Gancho";
import { Scene02Discovery } from "./scenes/Scene02Discovery";
import { Scene03RaioX } from "./scenes/Scene03RaioX";
import { Scene04Arquitetura } from "./scenes/Scene04Arquitetura";
import { Scene05Resultado } from "./scenes/Scene05Resultado";
import { Scene06Escala } from "./scenes/Scene06Escala";
import { Scene07ROI } from "./scenes/Scene07ROI";
import { Scene08Fechamento } from "./scenes/Scene08Fechamento";

const SCENE_COMPONENTS = [
  Scene01Gancho,
  Scene02Discovery,
  Scene03RaioX,
  Scene04Arquitetura,
  Scene05Resultado,
  Scene06Escala,
  Scene07ROI,
  Scene08Fechamento,
];

export const NovoAmbientePitch: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#143327" }}>
      {/* Trilha ambiente suave sob toda a apresentação */}
      <Audio src={staticFile("audio/bg_pad.wav")} volume={0.18} />

      <TransitionSeries>
        {SCENES.map((scene, idx) => {
          const Comp = SCENE_COMPONENTS[idx];
          const isLast = idx === SCENES.length - 1;
          const presentation = idx % 2 === 0 ? slide({ direction: "from-right" }) : fade();

          return (
            <React.Fragment key={scene.id}>
              <TransitionSeries.Sequence durationInFrames={scene.durationInFrames}>
                <Comp durationInFrames={scene.durationInFrames} />
                <Sequence from={scene.audioDelayFrames}>
                  <Audio src={staticFile(scene.audioFile)} volume={1.0} />
                </Sequence>
              </TransitionSeries.Sequence>

              {!isLast && (
                <TransitionSeries.Transition
                  presentation={presentation}
                  timing={springTiming({
                    config: { damping: 200 },
                    durationInFrames: TRANSITION_FRAMES,
                  })}
                />
              )}
            </React.Fragment>
          );
        })}
      </TransitionSeries>
    </AbsoluteFill>
  );
};
