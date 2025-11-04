import { Container } from "pixi.js";

export class Scene extends Container {
  constructor(manager) {
    super();
    this.manager = manager;
    this.interactive = true;
    this.sortableChildren = true;
  }

  /**
   * Called once when the scene becomes active.
   */
  onEnter(/* payload */) {}

  /**
   * Called once when the scene is removed.
   */
  onExit() {}

  /**
   * Called every frame with the delta time (in seconds).
   * @param {number} dt
   */
  update(dt) {}
}
