import { CARDINALS, DIRECTIONS, Move } from './hlt';
import { Networking } from './networking';

const network = new Networking('MyTypeScriptBot');

network.onFrame((gameMap, id) => {
  const moves: Move[] = [];

  for (let y = 0; y < gameMap.height; y++) {
    for (let x = 0; x < gameMap.width; x++) {
      const loc = { x, y };
      if (gameMap.getSite(loc).owner === id) {
        const direction = DIRECTIONS[Math.floor(Math.random() * DIRECTIONS.length)];
        moves.push(new Move(loc, direction));
      }
    }
  }

  network.sendMoves(moves);
});

// CARDINALS is exported for when you stop moving randomly.
void CARDINALS;
