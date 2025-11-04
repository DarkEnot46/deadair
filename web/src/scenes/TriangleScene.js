import { Graphics, Container } from "pixi.js";
import { Scene } from "../core/Scene.js";
import { COLORS, APP_WIDTH, APP_HEIGHT } from "../appConfig.js";
import { AudioScene } from "./audio/AudioScene.js";

export class TriangleScene extends Scene {
  onEnter() {
    this.elapsed = 0;
    this.triangle = this.#createTriangle();
    this.addChild(this.triangle);
    this.#setupContinueHint();

    this.eventMode = "static";
    this.cursor = "crosshair";
    this.on("pointertap", () => this.manager.changeScene(AudioScene));
  }

  onExit() {
    this.removeAllListeners();
  }

  update(dt) {
    this.elapsed += dt;
    const angle = this.elapsed;
    this.triangle.rotation = angle * 0.5;
    this.triangle.scale.set(1 + Math.sin(angle) * 0.05);
  }

  #createTriangle() {
    const g = new Graphics();
    g.beginFill(COLORS.accent, 0.25);
    g.lineStyle({ width: 4, color: COLORS.accent });
    const size = 220;
    g.moveTo(0, -size / 2);
    g.lineTo(-size / 2, size / 2);
    g.lineTo(size / 2, size / 2);
    g.closePath();
    g.endFill();

    const container = new Container();
    container.addChild(g);
    container.position.set(APP_WIDTH / 2, APP_HEIGHT / 2);
    return container;
  }

  #setupContinueHint() {
    // Placeholder for text label or animation cue.
  }
}
