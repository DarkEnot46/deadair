import { Container, Graphics, Text } from "pixi.js";
import { Scene } from "../../core/Scene.js";
import { COLORS, FONTS } from "../../appConfig.js";
import { MenuScene } from "../MenuScene.js";

export class AudioScene extends Scene {
  onEnter() {
    this.#drawLayout();
    this.#setupBackButton();
  }

  #drawLayout() {
    const waveform = new Graphics();
    waveform.lineStyle({ width: 2, color: COLORS.accent });
    waveform.drawRect(0, 0, 420, 140);
    waveform.position.set(480, 120);
    this.addChild(waveform);

    const hint = new Text("Audio player UI goes here", {
      fontFamily: FONTS.ui.family,
      fontSize: 16,
      fill: COLORS.accent
    });
    hint.position.set(waveform.x + 12, waveform.y + waveform.height + 24);
    this.addChild(hint);
  }

  #setupBackButton() {
    const button = new Text("back to menu", {
      fontFamily: FONTS.ui.family,
      fontSize: FONTS.ui.size,
      fill: COLORS.accent
    });
    button.interactive = true;
    button.cursor = "pointer";
    button.position.set(24, this.manager.app.screen.height - 64);
    button.on("pointertap", () => this.manager.changeScene(MenuScene));
    button.on("pointerover", () => (button.style.fill = COLORS.warning));
    button.on("pointerout", () => (button.style.fill = COLORS.accent));
    this.addChild(button);
  }
}
