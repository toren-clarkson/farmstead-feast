package io.farmsteadfeast;

import com.google.gson.JsonArray;
import org.bukkit.Bukkit;
import org.bukkit.event.*;
import org.bukkit.event.block.BlockPlaceEvent;

/** Native advancement triggers precede Paper's placement rollback; award after protection. */
final class PlacedMilestones implements Listener {
    private final JsonArray placements;
    PlacedMilestones(JsonArray placements){this.placements=placements;}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void placed(BlockPlaceEvent event){
        if(!event.canBuild())return;
        for(var entry:placements){var rule=entry.getAsJsonObject();
            if(!event.getBlockPlaced().getType().getKey().toString().equals(rule.get("block").getAsString()))continue;
            var advancement=Bukkit.getAdvancement(org.bukkit.NamespacedKey.fromString(rule.get("advancement").getAsString()));
            if(advancement!=null)event.getPlayer().getAdvancementProgress(advancement).awardCriteria(rule.get("criterion").getAsString());
        }
    }
}
