import { Text } from "pixi.js";
import { Scene } from "../core/Scene.js";
import { COLORS, FONTS } from "../appConfig.js";
import { TriangleScene } from "./TriangleScene.js";

export class MenuScene extends Scene {
  onEnter() {
    this.#drawTitle();
    this.#addButtons();
  }

  #drawTitle() {
    const title = new Text("mouse reactive triangle", {
      fontFamily: FONTS.ui.family,
      fontSize: 32,
      fill: COLORS.accent
    });
    title.anchor.set(0.5);
    title.position.set(this.manager.app.screen.width / 2, 120);
    this.addChild(title);
  }

  #addButtons() {
    const button = this.#createTextButton("enter", () => {
      this.manager.changeScene(TriangleScene);
    });
    button.position.set(
      this.manager.app.screen.width / 2,
      this.manager.app.screen.height / 2
    );
    this.addChild(button);
  }

  #createTextButton(label, onClick) {
    const text = new Text(label, {
      fontFamily: FONTS.ui.family,
      fontSize: FONTS.ui.size,
      fill: COLORS.accent
    });
    text.anchor.set(0.5);
    text.eventMode = "static";
    text.cursor = "pointer";
    text.on("pointertap", onClick);
    text.on("pointerover", () => (text.style.fill = COLORS.warning));
    text.on("pointerout", () => (text.style.fill = COLORS.accent));
    return text;
  }
}
