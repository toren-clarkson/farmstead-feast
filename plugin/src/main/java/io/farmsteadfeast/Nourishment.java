package io.farmsteadfeast;

import net.minecraft.core.component.DataComponents;
import net.minecraft.network.protocol.game.ClientboundSetPlayerInventoryPacket;
import net.minecraft.world.food.FoodProperties;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.Player;
import org.bukkit.event.*;
import org.bukkit.event.entity.EntityExhaustionEvent;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.player.*;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.persistence.PersistentDataType;
import java.util.*;

/** FD's exhaustion protection, independent of CNK's existing Saturation/feast buff. */
final class Nourishment implements Listener {
    private final NamespacedKey duration;
    private final Map<UUID,Map<Integer,net.minecraft.world.item.ItemStack>> shown=new HashMap<>();
    Nourishment(FarmsteadFeast plugin){duration=new NamespacedKey(plugin,"nourishment_ticks");}
    void start(FarmsteadFeast plugin){
        Bukkit.getPluginManager().registerEvents(this,plugin);
        Bukkit.getScheduler().runTaskTimer(plugin,()->{for(Player p:Bukkit.getOnlinePlayers())tick(p);},1,1);
    }
    int remaining(Player p){return p.getPersistentDataContainer().getOrDefault(duration,PersistentDataType.INTEGER,0);}
    void grant(Player p,int ticks){
        if(ticks<=0)return;
        p.getPersistentDataContainer().set(duration,PersistentDataType.INTEGER,Math.max(remaining(p),ticks));
        var advancement=Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/eat_nourishing_food"));
        if(advancement!=null)p.getAdvancementProgress(advancement).awardCriteria("nourishment");
    }
    void clear(Player p){p.getPersistentDataContainer().remove(duration);restore(p);}
    private boolean healingWithSaturation(Player p){
        return Boolean.TRUE.equals(p.getWorld().getGameRuleValue(GameRule.NATURAL_REGENERATION))&&p.getHealth()<p.getAttribute(Attribute.MAX_HEALTH).getValue()&&p.getSaturation()>0;
    }
    void tick(Player p){
        int ticks=remaining(p);if(ticks<=0||p.isDead()){restore(p);return;}
        if(!healingWithSaturation(p))p.setExhaustion(0);
        if(ticks==1){clear(p);return;}
        p.getPersistentDataContainer().set(duration,PersistentDataType.INTEGER,ticks-1);
        showEligibility(p);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void exhaust(EntityExhaustionEvent event){
        if(event.getEntity() instanceof Player p&&remaining(p)>0&&!healingWithSaturation(p))event.setCancelled(true);
    }
    private void send(Player p,int slot,net.minecraft.world.item.ItemStack stack){((CraftPlayer)p).getHandle().connection.send(new ClientboundSetPlayerInventoryPacket(slot,stack));}
    private void restore(Player p){var previous=shown.remove(p.getUniqueId());if(previous!=null)for(int slot:previous.keySet())send(p,slot,CraftItemStack.asNMSCopy(p.getInventory().getItem(slot)));}
    private void showEligibility(Player p){
        var previous=shown.computeIfAbsent(p.getUniqueId(),id->new HashMap<>());Set<Integer> current=new HashSet<>();
        for(int slot:new int[]{p.getInventory().getHeldItemSlot(),40}){
            var actual=CraftItemStack.asNMSCopy(p.getInventory().getItem(slot));var food=actual.get(DataComponents.FOOD);
            if(food==null||food.canAlwaysEat()||!actual.has(DataComponents.CONSUMABLE))continue;
            current.add(slot);
            if(net.minecraft.world.item.ItemStack.isSameItemSameComponents(actual,previous.getOrDefault(slot,net.minecraft.world.item.ItemStack.EMPTY)))continue;
            previous.put(slot,actual.copy());var visual=actual.copy();visual.set(DataComponents.FOOD,new FoodProperties(food.nutrition(),food.saturation(),true));send(p,slot,visual);
        }
        for(int slot:List.copyOf(previous.keySet()))if(!current.contains(slot)){send(p,slot,CraftItemStack.asNMSCopy(p.getInventory().getItem(slot)));previous.remove(slot);}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false) public void eatWhenFull(PlayerInteractEvent event){
        if(event.getAction()!=org.bukkit.event.block.Action.RIGHT_CLICK_AIR&&event.getAction()!=org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK)return;
        if(event.useItemInHand()==Event.Result.DENY||remaining(event.getPlayer())<=0||event.getPlayer().getFoodLevel()<20)return;
        // Preserve block interaction priority, just like ordinary eating.
        if(event.getClickedBlock()!=null&&event.getClickedBlock().getType().isInteractable()&&!event.getPlayer().isSneaking())return;
        var item=CraftItemStack.asNMSCopy(event.getItem());var food=item.get(DataComponents.FOOD);
        if(food==null||food.canAlwaysEat()||!item.has(DataComponents.CONSUMABLE))return;
        event.setUseItemInHand(Event.Result.DENY);
        ((CraftPlayer)event.getPlayer()).getHandle().startUsingItem(event.getHand()==EquipmentSlot.HAND?net.minecraft.world.InteractionHand.MAIN_HAND:net.minecraft.world.InteractionHand.OFF_HAND);
    }
    void close(){for(Player p:Bukkit.getOnlinePlayers())restore(p);}
    @EventHandler public void died(PlayerDeathEvent e){clear(e.getEntity());}
    @EventHandler public void quit(PlayerQuitEvent e){shown.remove(e.getPlayer().getUniqueId());}
}
