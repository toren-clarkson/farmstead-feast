package io.farmsteadfeast;

import com.google.gson.JsonArray;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.block.data.Directional;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.inventory.*;
import org.bukkit.event.world.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.joml.Vector3f;
import java.util.*;

/** Source barrel properties with original FD opaque cube appearances. */
final class Cabinets implements Listener {
    private final FarmsteadFeast plugin;
    private final NamespacedKey kindKey,displayKey,ownerKey;
    private final Set<String> names=new HashSet<>();
    private final Map<String,Block> loaded=new HashMap<>();
    private static final Component TITLE=Component.translatable("container.farmstead_feast.cabinet");
    Cabinets(FarmsteadFeast plugin,JsonArray definitions){
        this.plugin=plugin;kindKey=new NamespacedKey(plugin,"cabinet_kind");displayKey=new NamespacedKey(plugin,"cabinet_display");ownerKey=new NamespacedKey(plugin,"cabinet_owner");
        for(var value:definitions)names.add(value.getAsString());
    }
    private String pos(Block b){return b.getWorld().getUID()+":"+b.getX()+":"+b.getY()+":"+b.getZ();}
    private String kind(BlockState state){return state instanceof Barrel barrel?barrel.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING):null;}
    void start(){for(var world:Bukkit.getWorlds())for(var chunk:world.getLoadedChunks())load(chunk);Bukkit.getScheduler().runTaskTimer(plugin,this::tick,1,5);}
    void close(){loaded.clear();}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void placed(BlockPlaceEvent e){
        if(!e.canBuild()||e.getBlockPlaced().getType()!=Material.BARREL)return;
        for(String name:names)if(plugin.isItem(e.getItemInHand(),"farmstead_feast:"+name)){
            var block=e.getBlockPlaced();var data=(Directional)block.getBlockData();data.setFacing(e.getPlayer().getFacing().getOppositeFace());block.setBlockData(data,false);
            var barrel=(Barrel)block.getState();barrel.getPersistentDataContainer().set(kindKey,PersistentDataType.STRING,name);
            var custom=e.getItemInHand().getData(DataComponentTypes.CUSTOM_NAME);barrel.customName(custom==null?TITLE:custom);barrel.update(false,false);
            loaded.put(pos(block),block);render(block);return;
        }
    }
    private void tick(){for(var block:List.copyOf(loaded.values())){
        if(!block.getWorld().isChunkLoaded(block.getX()>>4,block.getZ()>>4))continue;
        if(!names.contains(kind(block.getState(false)))){removeDisplays(block);loaded.remove(pos(block));}else render(block);
    }}
    private void load(Chunk chunk){for(var tile:chunk.getTileEntities())if(names.contains(kind(tile))){loaded.put(pos(tile.getBlock()),tile.getBlock());render(tile.getBlock());}}
    private void render(Block block){
        if(!(block.getState(false) instanceof Barrel barrel))return;String name=kind(barrel);if(!names.contains(name))return;
        String uuid=barrel.getPersistentDataContainer().get(displayKey,PersistentDataType.STRING);Entity entity=null;
        if(uuid!=null)try{entity=block.getWorld().getEntity(UUID.fromString(uuid));}catch(IllegalArgumentException error){plugin.getLogger().warning("Invalid cabinet display ID at "+pos(block)+"; rebuilding display");}
        if(!(entity instanceof ItemDisplay)){
            var display=block.getWorld().spawn(block.getLocation().add(.5,.5,.5),ItemDisplay.class);display.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
            // Cover the backing barrel without coplanar faces flickering through.
            var transform=display.getTransformation();transform.getScale().set(new Vector3f(1.002f));display.setTransformation(transform);
            display.getPersistentDataContainer().set(ownerKey,PersistentDataType.STRING,pos(block));entity=display;
            barrel.getPersistentDataContainer().set(displayKey,PersistentDataType.STRING,display.getUniqueId().toString());barrel.update(false,false);
        }
        boolean open=((org.bukkit.block.data.type.Barrel)block.getBlockData()).isOpen();String model="farmstead_feast:"+name+(open?"_open":"");
        var display=(ItemDisplay)entity;var shown=display.getItemStack().getData(DataComponentTypes.ITEM_MODEL);
        int blockLight=0,skyLight=0;
        for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
            var outside=block.getRelative(face);if(outside.getY()<block.getWorld().getMinHeight()||outside.getY()>=block.getWorld().getMaxHeight())continue;
            blockLight=Math.max(blockLight,outside.getLightFromBlocks());skyLight=Math.max(skyLight,outside.getLightFromSky());
        }
        display.setBrightness(new Display.Brightness(blockLight,skyLight));
        if(shown==null||!shown.asString().equals(model)){var item=new ItemStack(Material.BARRIER);item.setData(DataComponentTypes.ITEM_MODEL,Key.key(model));display.setItemStack(item);}
        var facing=((Directional)block.getBlockData()).getFacing();display.setRotation(switch(facing){case EAST->-90;case SOUTH->-180;case WEST->-270;default->0;},0);
    }
    private void removeDisplays(Block block){for(var entity:block.getWorld().getNearbyEntities(block.getLocation().add(.5,.5,.5),.1,.1,.1))if(pos(block).equals(entity.getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING)))entity.remove();}
    private ItemStack drop(Barrel barrel){
        var item=plugin.item("farmstead_feast:"+kind(barrel));var name=barrel.customName();if(name!=null&&!name.equals(TITLE))item.setData(DataComponentTypes.CUSTOM_NAME,name);return item;
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void drops(BlockDropItemEvent e){
        if(!(e.getBlockState() instanceof Barrel barrel)||!names.contains(kind(barrel)))return;
        var expected=new ItemStack(Material.BARREL);if(barrel.customName()!=null)expected.setData(DataComponentTypes.CUSTOM_NAME,barrel.customName());
        for(var entity:e.getItems())if(entity.getItemStack().getAmount()==1&&entity.getItemStack().isSimilar(expected)){entity.setItemStack(drop(barrel));break;}
        removeDisplays(e.getBlock());loaded.remove(pos(e.getBlock()));
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void opened(InventoryOpenEvent e){refresh(e.getInventory());}
    @EventHandler(priority=EventPriority.MONITOR) public void closed(InventoryCloseEvent e){refresh(e.getInventory());}
    private void refresh(Inventory inventory){var location=inventory.getLocation();if(location!=null&&loaded.containsKey(pos(location.getBlock())))Bukkit.getScheduler().runTask(plugin,()->render(location.getBlock()));}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void explode(EntityExplodeEvent e){explosion(e.blockList(),e.getYield());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void explode(BlockExplodeEvent e){explosion(e.blockList(),e.getYield());}
    private void explosion(List<Block> blocks,float yield){
        for(var iterator=blocks.iterator();iterator.hasNext();){var block=iterator.next();if(!(block.getState() instanceof Barrel barrel)||!names.contains(kind(barrel)))continue;
            iterator.remove();var contents=barrel.getInventory().getContents();var item=drop(barrel);barrel.getInventory().clear();
            for(var viewer:List.copyOf(barrel.getInventory().getViewers()))viewer.closeInventory();
            removeDisplays(block);loaded.remove(pos(block));block.setType(Material.AIR,false);
            for(var stack:contents)if(stack!=null&&!stack.isEmpty())block.getWorld().dropItemNaturally(block.getLocation(),stack);
            if(Boolean.TRUE.equals(block.getWorld().getGameRuleValue(GameRule.DO_TILE_DROPS))&&Math.random()<yield)block.getWorld().dropItemNaturally(block.getLocation(),item);
        }
    }
    private ItemStack picked(Barrel barrel,boolean includeData){
        var item=drop(barrel);if(!includeData)return item;
        var level=((org.bukkit.craftbukkit.CraftWorld)barrel.getWorld()).getHandle();var block=barrel.getBlock();var entity=level.getBlockEntity(new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ()));
        var target=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item);var tag=entity.saveWithoutMetadata(level.registryAccess());var publicValues=tag.getCompoundOrEmpty("PublicBukkitValues");publicValues.remove(displayKey.toString());tag.put("PublicBukkitValues",publicValues);
        var output=net.minecraft.world.level.storage.TagValueOutput.createWrappingWithContext(net.minecraft.util.ProblemReporter.DISCARDING,level.registryAccess(),tag);
        net.minecraft.world.item.BlockItem.setBlockEntityData(target,entity.getType(),output);target.applyComponents(entity.collectComponents());
        return org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(target);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickBlockEvent e){if(e.getBlock().getState() instanceof Barrel barrel&&names.contains(kind(barrel))){e.setCancelled(true);Crates.pickItem(e.getPlayer(),picked(barrel,e.isIncludeData()),e.getTargetSlot());}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickEntityEvent e){var owner=e.getEntity().getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);var block=owner==null?null:loaded.get(owner);if(block!=null&&block.getState() instanceof Barrel barrel){e.setCancelled(true);Crates.pickItem(e.getPlayer(),picked(barrel,e.isIncludeData()),e.getTargetSlot());}}
    @EventHandler public void loaded(ChunkLoadEvent e){load(e.getChunk());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void unloaded(ChunkUnloadEvent e){loaded.values().removeIf(block->block.getChunk().equals(e.getChunk()));}
    @EventHandler public void entitiesLoaded(EntitiesLoadEvent e){for(var entity:e.getEntities()){
        var owner=entity.getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);var block=owner==null?null:loaded.get(owner);if(block==null)continue;
        if(!(block.getState() instanceof Barrel barrel)||!entity.getUniqueId().toString().equals(barrel.getPersistentDataContainer().get(displayKey,PersistentDataType.STRING)))entity.remove();
    }}
}
