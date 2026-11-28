package ru.hahgps.command.subcommands;

import org.bukkit.entity.Player;
import ru.hahgps.HahGpsPlugin;
import ru.hahgps.command.SubCommand;

import java.util.List;

/**
 * {@code /gps update} — обновлений больше нет. Апдейтер вырезан полностью:
 * ни релизов с GitHub, ни пререлизов; команда только печатает сообщение о
 * прекращении поддержки плагина.
 */
public class UpdateCommand implements SubCommand {

    @Override
    public String name() {
        return "update";
    }

    @Override
    public String usage() {
        return "/gps update";
    }

    @Override
    public String permission() {
        return "gps.use";
    }

    @Override
    public void execute(Player player, String[] args) {
        HahGpsPlugin plugin = HahGpsPlugin.getInstance();
        if (plugin != null) {
            player.sendMessage(plugin.getMessages().getPrefixed("support-ended"));
        }
    }

    @Override
    public List<String> tabComplete(Player player, String[] args) {
        return List.of();
    }
}
