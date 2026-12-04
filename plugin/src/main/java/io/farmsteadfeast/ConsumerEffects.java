package io.farmsteadfeast;

import com.google.gson.*;
import java.util.*;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.entity.Wolf;
import org.bukkit.event.*;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerItemConsumeEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;

/** Source DogFoodItem and PopsicleItem effects on actual event recipients. */
final class ConsumerEffects implements Listener {
    private final FarmsteadFeast plugin;
    private final Nourishment nourishment;
    private final JsonObject consumers;
    private final Set<String> horses=new HashSet<>();
    ConsumerEffects(FarmsteadFeast plugin,Nourishment nourishment,JsonObject consumers,JsonArray users){this.plugin=plugin;this.nourishment=nourishment;this.consumers=consumers;for(var v:users)horses.add(v.getAsString());}

    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void popsicle(PlayerItemConsumeEvent event){
        if(plugin.isItem(event.getItem(),"farmstead_feast:melon_popsicle"))event.getPlayer().setFireTicks(0);
        String id=plugin.identity(event.getItem());var spec=consumers.getAsJsonObject(id);
        if(spec==null||!plugin.isItem(event.getItem(),id))return;
        var player=event.getPlayer();
        if(spec.has("fire_ticks")&&!((org.bukkit.craftbukkit.entity.CraftPlayer)player).getHandle().fireImmune())player.setFireTicks(spec.get("fire_ticks").getAsInt());
        int ticks=spec.has("nourishment_ticks")?spec.get("nourishment_ticks").getAsInt():0;if(ticks>0&&(!spec.has("nourishment_chance")||Math.random()<spec.get("nourishment_chance").getAsDouble()))nourishment.grant(player,ticks);
        if(spec.has("extinguish")&&spec.get("extinguish").getAsBoolean())player.setFireTicks(0);
        if(spec.has("action"))switch(spec.get("action").getAsString()){
            case "milk_all"->nourishment.clear(player);
            case "milk_one"->removeOne(player,false);
            case "harmful_one"->removeOne(player,true);
            case "heal_two"->((org.bukkit.craftbukkit.entity.CraftPlayer)player).getHandle().heal(2f);
        }
        if(spec.has("effects"))for(var value:spec.getAsJsonArray("effects")){
            var action=value.getAsJsonObject();if(Math.random()>=action.get("probability").getAsDouble())continue;
            for(var effect:action.getAsJsonArray("effects")){
                var e=effect.getAsJsonObject();var type=PotionEffectType.getByKey(NamespacedKey.fromString(e.get("id").getAsString()));
                player.addPotionEffect(new PotionEffect(Objects.requireNonNull(type),e.get("duration").getAsInt(),e.get("amplifier").getAsInt()));
            }
        }
    }
    private void removeOne(org.bukkit.entity.Player player,boolean harmfulOnly){
        List<PotionEffectType> compatible=new ArrayList<>();
        for(var effect:player.getActivePotionEffects())if(!harmfulOnly||effect.getType().getEffectCategory()==PotionEffectType.Category.HARMFUL)compatible.add(effect.getType());
        if(!harmfulOnly&&nourishment.remaining(player)>0)compatible.add(null);
        if(compatible.isEmpty())return;
        var selected=compatible.get(java.util.concurrent.ThreadLocalRandom.current().nextInt(compatible.size()));
        if(selected==null)nourishment.clear(player);else player.removePotionEffect(selected);
    }

    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void horseFeed(PlayerInteractEntityEvent event){
        var player=event.getPlayer();var held=player.getInventory().getItem(event.getHand());
        if(!plugin.isItem(held,"farmstead_feast:horse_feed")||!horses.contains(event.getRightClicked().getType().getKey().toString()))return;
        if(!(event.getRightClicked() instanceof org.bukkit.entity.AbstractHorse horse)||horse.isDead()||!horse.isTamed())return;
        event.setCancelled(true);horse.setHealth(horse.getAttribute(Attribute.MAX_HEALTH).getValue());
        horse.addPotionEffect(new PotionEffect(PotionEffectType.SPEED,6000,1));horse.addPotionEffect(new PotionEffect(PotionEffectType.JUMP_BOOST,6000,0));
        horse.getWorld().playSound(horse.getLocation(),Sound.ENTITY_HORSE_EAT,.8f,.8f);
        horse.getWorld().spawnParticle(Particle.HAPPY_VILLAGER,horse.getLocation().add(0,.5,0),5,.3,.4,.3,.02);
        if(player.getGameMode()!=GameMode.CREATIVE){held.subtract(1);player.getInventory().setItem(event.getHand(),held);}
    }

    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true)
    public void dogFood(PlayerInteractEntityEvent event){
        var player=event.getPlayer();var inventory=player.getInventory();
        ItemStack held=event.getHand()==EquipmentSlot.HAND?inventory.getItemInMainHand():inventory.getItemInOffHand();
        if(!plugin.isItem(held,"farmstead_feast:dog_food"))return;
        if(!(event.getRightClicked() instanceof Wolf wolf)||wolf.isDead()||!wolf.isTamed())return;
        event.setCancelled(true); // Prevent the ordinary owner sit/stand interaction.
        wolf.setHealth(wolf.getAttribute(Attribute.MAX_HEALTH).getValue());
        wolf.addPotionEffect(new PotionEffect(PotionEffectType.SPEED,6000,0));
        wolf.addPotionEffect(new PotionEffect(PotionEffectType.STRENGTH,6000,0));
        wolf.addPotionEffect(new PotionEffect(PotionEffectType.RESISTANCE,6000,0));
        wolf.getWorld().playSound(wolf.getLocation(),Sound.ENTITY_GENERIC_EAT,.8f,.8f);
        wolf.getWorld().spawnParticle(Particle.HAPPY_VILLAGER,wolf.getLocation().add(0,.5,0),5,.3,.4,.3,.02);
        if(player.getGameMode()!=GameMode.CREATIVE){
            held.setAmount(held.getAmount()-1);
            for(ItemStack leftover:inventory.addItem(new ItemStack(Material.BOWL)).values())player.getWorld().dropItem(player.getLocation(),leftover);
        }
    }
}
