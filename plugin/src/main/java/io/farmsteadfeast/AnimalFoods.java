package io.farmsteadfeast;

import com.google.gson.JsonObject;
import net.minecraft.world.entity.ai.goal.TemptGoal;
import net.minecraft.world.item.ItemStack;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.craftbukkit.entity.CraftMob;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.Mob;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.world.*;
import java.lang.reflect.Field;
import java.util.*;
import java.util.function.Predicate;

/** Preserve native feeding and species-specific temptation behavior. */
final class AnimalFoods implements Listener {
    private final FarmsteadFeast plugin;
    private final JsonObject roles;
    private final Field items;
    private record Binding(TemptGoal goal,Predicate<ItemStack> original,Predicate<ItemStack> extended) {}
    private final Map<UUID,List<Binding>> bindings=new HashMap<>();
    AnimalFoods(FarmsteadFeast plugin,JsonObject roles)throws ReflectiveOperationException{
        this.plugin=plugin;this.roles=roles;items=TemptGoal.class.getDeclaredField("items");items.setAccessible(true);
    }
    private JsonObject role(org.bukkit.entity.Entity entity){return roles.getAsJsonObject(entity.getType().getKey().toString());}
    private boolean matches(JsonObject role,org.bukkit.inventory.ItemStack stack){
        for(var value:role.getAsJsonArray("items"))if(plugin.isItem(stack,value.getAsString()))return true;return false;
    }
    void start(){for(var world:Bukkit.getWorlds())for(var mob:world.getEntitiesByClass(Mob.class))track(mob);}
    @SuppressWarnings("unchecked") private void track(org.bukkit.entity.Entity entity){
        var role=role(entity);if(role==null||!(entity instanceof Mob mob)||bindings.containsKey(entity.getUniqueId()))return;
        List<Binding> changed=new ArrayList<>();
        try{
            for(var wrapped:((CraftMob)mob).getHandle().getGoalSelector().getAvailableGoals())if(wrapped.getGoal() instanceof TemptGoal goal){
                var original=(Predicate<ItemStack>)items.get(goal);
                var proxy=net.minecraft.core.registries.BuiltInRegistries.ITEM.getValue(net.minecraft.resources.Identifier.parse(role.get("proxy").getAsString()));
                if(!original.test(new ItemStack(proxy)))continue;
                Predicate<ItemStack> extended=original.or(stack->!stack.isEmpty()&&matches(role,CraftItemStack.asBukkitMirror(stack)));
                items.set(goal,extended);changed.add(new Binding(goal,original,extended));
            }
        }catch(IllegalAccessException error){throw new IllegalStateException("Incompatible Paper 26.3 temptation predicate",error);}
        bindings.put(entity.getUniqueId(),changed);
    }
    private void forget(UUID id){
        var changed=bindings.remove(id);if(changed==null)return;
        try{for(var binding:changed)if(items.get(binding.goal())==binding.extended())items.set(binding.goal(),binding.original());}
        catch(IllegalAccessException error){throw new IllegalStateException("Unable to restore native temptation predicate",error);}
    }
    void close(){for(var id:List.copyOf(bindings.keySet()))forget(id);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void spawned(CreatureSpawnEvent e){track(e.getEntity());}
    @EventHandler public void loaded(EntitiesLoadEvent e){for(var entity:e.getEntities())track(entity);}
    @EventHandler public void unloaded(EntitiesUnloadEvent e){for(var entity:e.getEntities())forget(entity.getUniqueId());}
    @EventHandler public void removed(EntityRemoveEvent e){forget(e.getEntity().getUniqueId());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void feed(PlayerInteractEntityEvent e){
        var role=role(e.getRightClicked());var player=e.getPlayer();
        if(role==null||!(e.getRightClicked() instanceof Mob mob)||mob.isDead()||player.getGameMode()==GameMode.SPECTATOR||!matches(role,player.getInventory().getItem(e.getHand())))return;
        var nativePlayer=((CraftPlayer)player).getHandle();var hand=e.getHand()==org.bukkit.inventory.EquipmentSlot.HAND?net.minecraft.world.InteractionHand.MAIN_HAND:net.minecraft.world.InteractionHand.OFF_HAND;
        var original=nativePlayer.getItemInHand(hand);var proxyType=net.minecraft.core.registries.BuiltInRegistries.ITEM.getValue(net.minecraft.resources.Identifier.parse(role.get("proxy").getAsString()));
        var proxy=original.transmuteCopy(proxyType);e.setCancelled(true);nativePlayer.setItemInHand(hand,proxy);
        var handle=((CraftMob)mob).getHandle();boolean freshStew=handle instanceof net.minecraft.world.entity.animal.cow.MushroomCow cow&&cow.stewEffects==null;
        try{if(handle.interact(nativePlayer,hand,net.minecraft.world.phys.Vec3.ZERO).consumesAction()){
            if(freshStew&&handle instanceof net.minecraft.world.entity.animal.cow.MushroomCow cow&&cow.stewEffects!=null&&role.has("stew_effects"))for(var entry:role.getAsJsonObject("stew_effects").entrySet())if(plugin.isItem(CraftItemStack.asBukkitMirror(original),entry.getKey())){
                var effect=entry.getValue().getAsJsonObject();var holder=net.minecraft.core.registries.BuiltInRegistries.MOB_EFFECT.get(net.minecraft.resources.Identifier.parse(effect.get("id").getAsString())).orElseThrow();
                cow.stewEffects=new net.minecraft.world.item.component.SuspiciousStewEffects(List.of(new net.minecraft.world.item.component.SuspiciousStewEffects.Entry(holder,effect.get("duration").getAsInt())));break;
            }
            if(e.getHand()==org.bukkit.inventory.EquipmentSlot.HAND)player.swingMainHand();else player.swingOffHand();}}
        finally{
            var current=nativePlayer.getItemInHand(hand);
            if(ItemStack.matches(current,proxy))nativePlayer.setItemInHand(hand,original.copyWithCount(proxy.getCount()));
        }
    }
}
