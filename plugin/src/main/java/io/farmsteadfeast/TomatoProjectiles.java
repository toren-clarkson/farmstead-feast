package io.farmsteadfeast;

import io.papermc.paper.datacomponent.DataComponentTypes;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.EntityDamageByEntityEvent;

/** Canonical CNK projectiles retain their secret variant and gain FD's combat milestone. */
final class TomatoProjectiles implements Listener {
    private boolean rotten(Snowball projectile){var model=projectile.getItem().getData(DataComponentTypes.ITEM_MODEL);return model!=null&&(model.asString().equals("cnk:rotten_tomato")||model.asString().equals("cnk:very_rotten_tomato"));}
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void damage(EntityDamageByEntityEvent event){if(event.getDamager() instanceof Snowball projectile&&rotten(projectile))event.setDamage(0);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void milestone(EntityDamageByEntityEvent event){
        if(!((org.bukkit.craftbukkit.entity.CraftEntity)event.getEntity()).getHandle().getType().builtInRegistryHolder().is(net.minecraft.tags.EntityTypeTags.RAIDERS)||!(event.getDamager() instanceof Snowball projectile)||!rotten(projectile)||!(projectile.getShooter() instanceof Player player)||event.getCause()!=org.bukkit.event.entity.EntityDamageEvent.DamageCause.PROJECTILE)return;
        var advancement=Bukkit.getAdvancement(new NamespacedKey("farmstead_feast","main/hit_raider_with_rotten_tomato"));if(advancement!=null){var progress=player.getAdvancementProgress(advancement);for(var criterion:progress.getRemainingCriteria())progress.awardCriteria(criterion);}
    }
}
