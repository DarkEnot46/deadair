import { Assets, Sprite, Texture } from "pixi.js";
import { Scene } from "../core/Scene.js";
import { COLORS } from "../appConfig.js";
import { MenuScene } from "./MenuScene.js";

export class BootScene extends Scene {
  constructor(manager) {
    super(manager);
    this.progressBar = null;
    this.progressMask = null;
  }

  async onEnter() {
    this.#buildLoaderUI();
    Assets.backgroundLoad([
      // Queue pack manifests here when assets are ready.
    ]);

    await this.#simulateStartup();
    this.manager.changeScene(MenuScene);
  }

  async #simulateStartup() {
    const start = performance.now();
    const minimumMs = 750;
    let progressed = 0;

    return new Promise((resolve) => {
      const update = (ms) => {
        const elapsed = ms - start;
        progressed = Math.min(1, elapsed / minimumMs);
        this.progressMask.width =
          this.progressBar.width * progressed;
        if (progressed >= 1) {
          resolve();
        } else {
          requestAnimationFrame(update);
        }
      };
      requestAnimationFrame(update);
    });
  }

  #buildLoaderUI() {
    const frame = Sprite.from(Texture.WHITE);
    frame.tint = COLORS.accent;
    frame.width = 320;
    frame.height = 12;
    frame.anchor.set(0.5);
    frame.position.set(this.manager.app.screen.width / 2, this.manager.app.screen.height / 2);
    this.addChild(frame);

    const bar = Sprite.from(Texture.WHITE);
    bar.tint = COLORS.accent;
    bar.width = frame.width - 8;
    bar.height = frame.height - 8;
    bar.anchor.set(0.5);
    bar.position.copyFrom(frame.position);
    this.addChild(bar);

    const mask = Sprite.from(Texture.WHITE);
    mask.tint = COLORS.background;
    mask.anchor.set(0, 0.5);
    mask.position.set(bar.x - bar.width / 2, bar.y);
    mask.height = bar.height;
    mask.width = bar.width;
    this.addChild(mask);

    bar.mask = mask;
    this.progressBar = bar;
    this.progressMask = mask;
  }
}
