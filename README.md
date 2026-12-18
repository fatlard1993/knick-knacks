# Knick Knacks

<a href="https://fatlard1993.github.io/ender-index/mod/github/fatlard1993/knick-knacks"><img src="https://fatlard1993.github.io/ender-index/badge.svg" alt="Get it on ender index"></a>

Set a loaf, a book or a potion down on a table, a shelf or the floor, and it stays there.

A room is furniture and then everything on the furniture: a loaf on the counter, a book left out, a compass on the desk. Vanilla gives the furniture and none of the rest, so a table stays bare however well it is built.

![A table set with bread, books, a cookie and potions, and on the wall above it a sword, a map, an enchanted book and clocks](screenshots/table.jpg)

## Setting something down

Hold the thing in your **off hand**, **sneak**, and **right-click a block with an empty main hand**: its top, its side or its underside. One of it leaves your hand and lies where you clicked.

- **Most things lie flat, face up; bottles and flowers stand.** Four to a block, and the same thing set down on itself piles, up to eight.
- **On the side of a block it hangs flat against it**, like a framed item without the frame; on the underside it hangs below, upright and facing you.
- **Vanilla goes first.** Only where the thing would do nothing to that block is it set down instead.
- **Hold right-click on food or drink** to eat or drink it, and right-click a book to read it.
- **Hit** it to pick up the top of the pile, **sneak and hit** to pick up the whole pile, and **sneak and right-click** to turn it.

## Learn more

- [Setting something down](docs/setting-down.md): what lies flat and what stands, what vanilla does first, what it rests on, where on a block it goes, hanging on a wall or from a ceiling, and piles.
- [Using, turning and picking up](docs/using.md): eating and drinking from a table, reading a book, bottles that break, rockets that launch, things that glow and give off motes, and what happens when what it rests on goes.
- [With other mods](docs/other-mods.md): glue from [Kragle](https://github.com/fatlard1993/kragle), and what [block-tip](https://github.com/fatlard1993/block-tip) says about a thing set down.

## For server owners

### Installing

Server-side only, beside [Fabric API](https://modrinth.com/mod/fabric-api). What is set down is drawn with the game's own display entities, so players connect with an unmodified client and see it all. Singleplayer works too.

### Tags

A server or a mod sorts its own things with item tags, all in the `knick-knacks-justfatlard` namespace:

| Tag | What it does |
|-----|--------------|
| `stands` | Stands upright on a table rather than lying flat (bottles, small flowers) |
| `keeps_vanilla` | Never set down: the off hand's click is left to vanilla (boats; buckets always are) |
| `sets_down` | Set down even where vanilla would use it on the block (rockets) |
| `shatters` | Breaks when shot (bottles) |
| `launches` | Goes up on a redstone pulse (rockets) |
| `glows` | Lights the air it sits in |
| `motes/portal`, `motes/end_rod`, `motes/smoke`, `motes/glow`, `motes/enchant` | Gives off those particles |

### Development

Installing and the map of the source are in [DEVELOPMENT.md](DEVELOPMENT.md).

### License

MIT, see [LICENSE](LICENSE).
