import { Container } from "pixi.js";

export class SceneManager extends Container {
  constructor(app) {
    super();
    this.app = app;
    this.currentScene = null;
    this.pendingScene = null;
    this.pendingPayload = null;

    this.app.ticker.add(this.update, this);
  }

  changeScene(SceneClass, payload = null) {
    this.pendingScene = SceneClass;
    this.pendingPayload = payload;
  }

  update(deltaFrames) {
    const dt = deltaFrames / 60;

    if (this.pendingScene) {
      if (this.currentScene) {
        this.currentScene.onExit();
        this.removeChild(this.currentScene);
      }
      this.currentScene = new this.pendingScene(this);
      this.addChild(this.currentScene);
      this.currentScene.onEnter(this.pendingPayload);
      this.pendingScene = null;
      this.pendingPayload = null;
    }

    if (this.currentScene && this.currentScene.update) {
      this.currentScene.update(dt);
    }
  }
}
