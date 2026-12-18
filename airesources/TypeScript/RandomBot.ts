import { DIRECTIONS, Move } from './hlt';
import { Networking } from './networking';

const network = new Networking('RandomTypeScriptBot');

network.onFrame((gameMap, id) => {
  const moves: Move[] = [];
  for (let y = 0; y < gameMap.height; y++) {
    for (let x = 0; x < gameMap.width; x++) {
      if (gameMap.getSite({ x, y }).owner === id) {
        moves.push(new Move({ x, y }, DIRECTIONS[Math.floor(Math.random() * 5)]));
      }
    }
  }
  network.sendMoves(moves);
});
