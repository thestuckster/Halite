export const STILL = 0;
export const NORTH = 1;
export const EAST = 2;
export const SOUTH = 3;
export const WEST = 4;

export type Direction = 0 | 1 | 2 | 3 | 4;

export const DIRECTIONS: Direction[] = [STILL, NORTH, EAST, SOUTH, WEST];
export const CARDINALS: Direction[] = [NORTH, EAST, SOUTH, WEST];

export interface Location {
  x: number;
  y: number;
}

export class Site {
  constructor(
    public owner = 0,
    public strength = 0,
    public production = 0,
  ) {}
}

export class Move {
  constructor(
    public loc: Location,
    public direction: Direction = STILL,
  ) {}
}

export class GameMap {
  readonly contents: Site[][] = [];

  constructor(
    readonly width = 0,
    readonly height = 0,
  ) {
    for (let y = 0; y < height; y++) {
      const row: Site[] = [];
      for (let x = 0; x < width; x++) {
        row.push(new Site());
      }
      this.contents.push(row);
    }
  }

  inBounds(l: Location): boolean {
    return l.x >= 0 && l.x < this.width && l.y >= 0 && l.y < this.height;
  }

  getDistance(l1: Location, l2: Location): number {
    let dx = Math.abs(l1.x - l2.x);
    let dy = Math.abs(l1.y - l2.y);
    if (dx > this.width / 2) dx = this.width - dx;
    if (dy > this.height / 2) dy = this.height - dy;
    return dx + dy;
  }

  getAngle(l1: Location, l2: Location): number {
    let dx = l2.x - l1.x;
    let dy = l2.y - l1.y;

    if (dx > this.width - dx) dx -= this.width;
    else if (-dx > this.width + dx) dx += this.width;

    if (dy > this.height - dy) dy -= this.height;
    else if (-dy > this.height + dy) dy += this.height;

    return Math.atan2(dy, dx);
  }

  getLocation(loc: Location, direction: Direction): Location {
    let { x, y } = loc;
    if (direction === NORTH) y -= 1;
    else if (direction === EAST) x += 1;
    else if (direction === SOUTH) y += 1;
    else if (direction === WEST) x -= 1;

    x = ((x % this.width) + this.width) % this.width;
    y = ((y % this.height) + this.height) % this.height;
    return { x, y };
  }

  getSite(l: Location, direction: Direction = STILL): Site {
    const { x, y } = this.getLocation(l, direction);
    return this.contents[y][x];
  }
}
