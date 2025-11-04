import { Application } from "pixi.js";
import { APP_WIDTH, APP_HEIGHT, COLORS } from "./appConfig.js";
import { SceneManager } from "./core/SceneManager.js";
import { BootScene } from "./scenes/BootScene.js";

async function createApp() {
  const app = new Application();
  await app.init({
    width: APP_WIDTH,
    height: APP_HEIGHT,
    backgroundColor: COLORS.background,
    antialias: false,
    resolution: window.devicePixelRatio || 1,
    autoDensity: true
  });

  const container = document.getElementById("app");
  container.appendChild(app.canvas);

  const sceneRoot = new SceneManager(app);
  app.stage.addChild(sceneRoot);
  sceneRoot.changeScene(BootScene);

  window.addEventListener("resize", () => resizeCanvas(app));
  resizeCanvas(app);
}

function resizeCanvas(app) {
  const parent = app.canvas.parentElement;
  if (!parent) return;

  const scale = Math.min(
    parent.clientWidth / APP_WIDTH,
    parent.clientHeight / APP_HEIGHT
  );

  app.canvas.style.transformOrigin = "top left";
  app.canvas.style.transform = `scale(${scale})`;
}

createApp();
