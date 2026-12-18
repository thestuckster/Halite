import { EventEmitter } from 'events';
import * as readline from 'readline';
import { GameMap, Move } from './hlt';

const splitToInts = (s: string): number[] =>
  s.trim().split(' ').map((v) => parseInt(v, 10));

export class Networking extends EventEmitter {
  id = 0;
  width = 0;
  height = 0;
  private productions: number[][] = [];
  private messageCount = 0;

  constructor(botName: string) {
    super();

    const rl = readline.createInterface({ input: process.stdin });
    rl.on('line', (line: string) => {
      switch (this.messageCount++) {
        case 0: // player ID
          this.id = parseInt(line, 10);
          break;
        case 1: // map dimensions
          [this.width, this.height] = splitToInts(line);
          break;
        case 2: // productions
          this.deserializeProductions(line);
          break;
        case 3: // initial map
          break;
        default: // every later line is a frame
          this.emit('map', this.deserializeMap(line), this.id);
      }
    });

    Networking.sendString(botName);
  }

  onFrame(handler: (gameMap: GameMap, id: number) => void): void {
    this.on('map', handler);
  }

  sendMoves(moves: Move[]): void {
    Networking.sendString(
      moves.map((m) => `${m.loc.x} ${m.loc.y} ${m.direction}`).join(' '),
    );
  }

  private deserializeProductions(line: string): void {
    const flat = splitToInts(line);
    for (let y = 0; y < this.height; y++) {
      this.productions.push(flat.slice(y * this.width, (y + 1) * this.width));
    }
  }

  private deserializeMap(line: string): GameMap {
    const flat = splitToInts(line);
    const m = new GameMap(this.width, this.height);
    let i = 0;
    let x = 0;
    let y = 0;

    // Run-length encoded owners: (count, owner) pairs until the map is full.
    while (y !== m.height) {
      const counter = flat[i++];
      const owner = flat[i++];
      for (let c = 0; c < counter; c++) {
        m.contents[y][x].owner = owner;
        x += 1;
        if (x === m.width) {
          x = 0;
          y += 1;
        }
      }
    }

    // Then one strength value per cell, row-major.
    for (y = 0; y < m.height; y++) {
      for (x = 0; x < m.width; x++) {
        m.contents[y][x].strength = flat[i++];
        m.contents[y][x].production = this.productions[y][x];
      }
    }
    return m;
  }

  static sendString(s: string): void {
    process.stdout.write(`${s}\n`);
  }
}
