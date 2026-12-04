package io.farmsteadfeast;

import net.minecraft.core.component.DataComponents;
import net.minecraft.world.food.FoodProperties;
import org.bukkit.*;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.world.EntitiesLoadEvent;
import org.bukkit.inventory.*;
import java.util.Set;

/** Per-stack equivalent of FD's three default-component soup overrides. */
final class VanillaFoods implements Listener {
    private static final Set<Material> SOUPS=Set.of(Material.MUSHROOM_STEW,Material.BEETROOT_SOUP,Material.RABBIT_STEW);
    private final FarmsteadFeast plugin;
    VanillaFoods(FarmsteadFeast plugin){this.plugin=plugin;}
    ItemStack normalize(ItemStack item){
        if(item==null||!SOUPS.contains(item.getType())||!plugin.identity(item).equals(item.getType().getKey().toString()))return item;
        var stack=CraftItemStack.asNMSCopy(item);var model=stack.get(DataComponents.ITEM_MODEL);
        if(!java.util.Objects.equals(model,stack.getItem().components().get(DataComponents.ITEM_MODEL)))return item;
        stack.set(DataComponents.MAX_STACK_SIZE,16);
        if(item.getType()==Material.RABBIT_STEW)stack.set(DataComponents.FOOD,new FoodProperties(14,21,false));
        return CraftItemStack.asBukkitCopy(stack);
    }
    void refresh(Inventory inventory){for(int slot=0;slot<inventory.getSize();slot++){
        var before=inventory.getItem(slot);var after=normalize(before);if(!java.util.Objects.equals(before,after))inventory.setItem(slot,after);
    }}
    void start(){
        for(var world:Bukkit.getWorlds())for(var item:world.getEntitiesByClass(org.bukkit.entity.Item.class))item.setItemStack(normalize(item.getItemStack()));
        Bukkit.getScheduler().runTaskTimer(plugin,()->{for(var player:Bukkit.getOnlinePlayers())refresh(player.getInventory());},1,20);
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void spawn(ItemSpawnEvent e){e.getEntity().setItemStack(normalize(e.getEntity().getItemStack()));}
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void pickup(EntityPickupItemEvent e){e.getItem().setItemStack(normalize(e.getItem().getItemStack()));}
    @EventHandler public void load(EntitiesLoadEvent e){for(var entity:e.getEntities())if(entity instanceof org.bukkit.entity.Item item)item.setItemStack(normalize(item.getItemStack()));}
    @EventHandler public void join(PlayerJoinEvent e){refresh(e.getPlayer().getInventory());}
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void open(InventoryOpenEvent e){refresh(e.getInventory());refresh(e.getPlayer().getInventory());}
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void move(InventoryMoveItemEvent e){e.setItem(normalize(e.getItem()));}
    @EventHandler(priority=EventPriority.HIGH) public void craft(PrepareItemCraftEvent e){e.getInventory().setResult(normalize(e.getInventory().getResult()));}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void click(InventoryClickEvent e){Bukkit.getScheduler().runTask(plugin,()->{refresh(e.getInventory());refresh(e.getWhoClicked().getInventory());});}
}
