# API grounding

Every fake function, hook name and lint rule traces to one of the sources below.
All pages were fetched on 14 December 2026. Where the official GitBook is silent,
the source is marked as a write-up or a convention and the kit says so in the
README.

## Official plugin documentation

| Claim | Source |
| --- | --- |
| A plugin is a single `.py` file in `Plugins/`; the plugin system is Python 3.4/3.8 | https://plugins.phbot.org/ |
| A packet hook returns `True` to keep the packet, `False` to drop it | https://plugins.phbot.org/example-plugins |
| `QtBind.init(ModuleName, TabName)` returns the handle; `ModuleName` must be `__name__`; only call it at load | https://plugins.phbot.org/gui-api |
| Widget and list calls (`createButton`, `createCheckBox`, `createLabel`, `createLineEdit`, `createList`, `createCombobox`, `setText`, `setChecked`, `text`, `destroy`, `move`, `isChecked`, `clear`, `append`, `currentIndex`, `remove`, `removeAt`, `getItems`) and their argument order | https://plugins.phbot.org/gui-api |
| Hooks: `finished`, `connected`, `disconnected`, `handle_joymax(opcode, data)`, `handle_silkroad(opcode, data)`, `joined_game()`, `teleported()`, `event_loop()`, `character_listing(args)`, `handle_chat(t, player, msg)`, `handle_event(t, data)` | https://plugins.phbot.org/phbot-api/events |
| `joined_game` fires when the character is selected and **no character data has been loaded yet** | https://plugins.phbot.org/phbot-api/events |
| `event_loop` fires every 500 ms | https://plugins.phbot.org/phbot-api/events |
| `handle_event` ids 0-10 (unique spawn, hunter, thief, transport died, player attacking, rare drop, item drop, died, alchemy finished, GM spawned, level up) | https://plugins.phbot.org/phbot-api/events |
| `log(text)` returns `None` | https://plugins.phbot.org/phbot-api/log |
| `phBotChat.All/Party/Guild/Union/Stall/Global/Private/Note/Notice/ClientNotice`, returning True/False | https://plugins.phbot.org/chat-api |
| Script command functions take one list, `args[0]` is the command name, the return value is milliseconds to sleep | https://plugins.phbot.org/handling-script-commands |
| `inject_joymax(opcode, data, encrypted)` and `inject_silkroad(...)`, opcode unsigned short, data bytes | https://plugins.phbot.org/phbot-api/packet-injection |
| `get_character_data()` shape (server, name, region, x, y, z, hp, mp, level, gold, ...) and that it can be empty | https://plugins.phbot.org/phbot-api/character |
| `get_position()`, `get_skills()`, `get_active_skills()`, `get_mastery()` | https://plugins.phbot.org/phbot-api/character |
| `get_party()` keyed by party id, `hp_percent`/`mp_percent` 0-10 | https://plugins.phbot.org/phbot-api/party |
| `get_monsters()` keyed by monster id | https://plugins.phbot.org/phbot-api/monsters |
| `get_inventory()` shape (`size`, `gold`, `items` with `None` for empty slots) | https://plugins.phbot.org/phbot-api/inventory |
| `get_pets()` and the pet type strings (`fellow`, `horse`, `pick`, `transport`, `wolf`, `none`) | https://plugins.phbot.org/phbot-api/pets |
| `get_guild()`, `get_academy()`, `get_locale()`, `get_encoding()`, `get_client()`, `get_drops()`, `get_quests()`, `get_taxi()` | https://plugins.phbot.org/phbot-api/ (Guild, Academy, Locale, Encoding, Client, Drops, Quests, Taxi pages) |
| `get_item(id)`, `get_item_string(str)`, `get_monster(id)`, `get_monster_string(str)`, `get_skill(id)`, `get_zone_name(region)` | https://plugins.phbot.org/phbot-api/game-data |
| `get_config_dir()`, `get_config_path()`, `get_log_dir()` (trailing slash on the directories) | https://plugins.phbot.org/phbot-api/config |
| `start_bot`, `stop_bot`, `start_trace`, `stop_trace`, `start_trade`, `stop_trade` return True/False | https://plugins.phbot.org/phbot-api/botting |
| `move_to(x, y, z)`, `move_to_region(region, x, y, z)` | https://plugins.phbot.org/phbot-api/movement |
| `generate_path(x, y)`, `generate_script(region, x, y, z)` | https://plugins.phbot.org/phbot-api/paths |
| `set_training_position`, `set_training_script`, `set_training_radius`, `get_training_area`, `set_training_area` | https://plugins.phbot.org/phbot-api/training-area |
| `start_script(str)`, `stop_script()` | https://plugins.phbot.org/phbot-api/script |
| `get_teleport_data(source, destination)` | https://plugins.phbot.org/phbot-api/teleport |
| `get_version`, `select_character`, `set_profile`, `get_profile`, `disconnect`, `show_notification`, `play_wav`, `minimize`, `unminimize` | https://plugins.phbot.org/phbot-api/misc |
| `sort_inventory()`, `add_alchemy(dict)`, `alchemy_update(slot, success, plus)` | https://plugins.phbot.org/phbot-api/inventory, /alchemy |
| Walk-script line format and the built-in commands (`walk`, `teleport`, `wait`, `cast`, `use`, `quest`, ...) | https://guide.phbot.org/phbot/script-commands |

## Write-ups read from live plugin source

| Claim | Source |
| --- | --- |
| `pName`, `pVersion`, `pAuthor`, `pUrl` are module-level names every plugin sets | https://www.mohamedgado.com/writing/phbot-plugin-python-api (11 Nov 2026) |
| A hook that falls off the end returns `None`; what phBot does with that is not documented | same |
| `QtBind.init(__name__, pName)`, callbacks passed by name as strings | same |
| Chat type numbers: 1 all, 2 private, 3 guild, 4 party, 5 global, 6 note, 7 stall, 11 union | same |
| Some `QtBind` methods are missing on some phBot builds | same |
| `handle_chat` also fires for the plugin's own messages | same |
| Plugin script commands: no registration call, `args[0]` is the command name, `return 0` | https://www.mohamedgado.com/writing/phbot-walk-scripts-commands (2 Dec 2026) |
| `start_script`/`stop_script`/`set_training_script` used from plugins to run scripts | same |
| `pName`/`pVersion` in every plugin of the two largest public plugin collections | https://github.com/Vette1123/phbot-plugins, https://github.com/fascinate78/phbot-plugins |

## What is not grounded

- What phBot does when a packet hook returns `None`. The kit treats it as a
  contract violation instead of guessing.
- The exact widget geometry behaviour of `QtBind` (the fake stores the numbers
  and never lays anything out).
- Which `QtBind` methods exist on a given phBot build.
- Anything about packet layouts or opcodes. The kit has no protocol knowledge,
  by design.
