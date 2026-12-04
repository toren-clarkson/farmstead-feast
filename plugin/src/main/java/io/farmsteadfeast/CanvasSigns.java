package io.farmsteadfeast;

import com.google.gson.JsonObject;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.block.sign.Side;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.world.*;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.joml.Vector3f;
import java.util.*;

/** Native editable signs, with original canvas polygons layered over their wood. */
final class CanvasSigns implements Listener {
    private final FarmsteadFeast plugin;
    private final JsonObject definitions;
    private final NamespacedKey kindKey,itemKey,displayKey,ownerKey;
    private final Map<String,Block> loaded=new HashMap<>();
    CanvasSigns(FarmsteadFeast plugin,JsonObject spec){this.plugin=plugin;definitions=spec.getAsJsonObject("definitions");kindKey=new NamespacedKey(plugin,"canvas_sign_kind");itemKey=new NamespacedKey(plugin,"canvas_sign_item");displayKey=new NamespacedKey(plugin,"canvas_sign_display");ownerKey=new NamespacedKey(plugin,"canvas_sign_owner");}
    private String pos(Block block){return block.getWorld().getUID()+":"+block.getX()+":"+block.getY()+":"+block.getZ();}
    private String kind(BlockState state){return state instanceof Sign sign?sign.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING):null;}
    private boolean owned(BlockState state){return definitions.has(Objects.toString(kind(state),""));}
    void start(){for(var world:Bukkit.getWorlds())for(var chunk:world.getLoadedChunks())load(chunk);Bukkit.getScheduler().runTaskTimer(plugin,this::tick,1,5);}
    void close(){loaded.clear();}
    private void load(Chunk chunk){for(var tile:chunk.getTileEntities())if(owned(tile)){loaded.put(pos(tile.getBlock()),tile.getBlock());render(tile.getBlock());}}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void placed(BlockPlaceEvent event){
        if(!event.canBuild()||!(event.getBlockPlaced().getState() instanceof Sign sign))return;String id=plugin.identity(event.getItemInHand());if(!id.startsWith("farmstead_feast:"))return;String name=id.substring("farmstead_feast:".length());if(!definitions.has(name))return;
        sign.getPersistentDataContainer().set(kindKey,PersistentDataType.STRING,name);sign.getPersistentDataContainer().set(itemKey,PersistentDataType.BYTE_ARRAY,clean(event.getItemInHand()).serializeAsBytes());sign.getPersistentDataContainer().remove(displayKey);
        var definition=definitions.getAsJsonObject(name);if(definition.get("dark").getAsBoolean()&&!hasCopiedText(event.getItemInHand())){sign.getSide(Side.FRONT).setColor(DyeColor.WHITE);if(definition.get("hanging").getAsBoolean())sign.getSide(Side.BACK).setColor(DyeColor.WHITE);}
        sign.update(false,false);loaded.put(pos(sign.getBlock()),sign.getBlock());render(sign.getBlock());
    }
    private boolean hasCopiedText(ItemStack item){return org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item).getComponentsPatch().map.get(net.minecraft.core.component.DataComponents.SIGN_TEXT_FRONT) instanceof net.minecraft.world.level.block.entity.SignText;}
    private void tick(){for(var block:List.copyOf(loaded.values())){if(!block.getWorld().isChunkLoaded(block.getX()>>4,block.getZ()>>4))continue;if(!owned(block.getState())){removeDisplays(block);loaded.remove(pos(block));}else render(block);}}
    private void render(Block block){
        if(!(block.getState() instanceof Sign sign)||!owned(sign))return;String name=kind(sign);boolean hanging=definitions.getAsJsonObject(name).get("hanging").getAsBoolean();boolean wall=block.getBlockData() instanceof org.bukkit.block.data.Directional;
        var state=((org.bukkit.craftbukkit.block.data.CraftBlockData)block.getBlockData()).getState();String variant=wall?(hanging?"wall_hanging":"wall"):hanging?(state.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.ATTACHED)?"attached":"hanging"):"standing";
        String uuid=sign.getPersistentDataContainer().get(displayKey,PersistentDataType.STRING);Entity entity=null;if(uuid!=null)try{entity=block.getWorld().getEntity(UUID.fromString(uuid));}catch(IllegalArgumentException error){plugin.getLogger().warning("Invalid canvas-sign display ID at "+pos(block)+"; rebuilding");}
        if(!(entity instanceof ItemDisplay)||!pos(block).equals(entity.getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING))){
            var display=block.getWorld().spawn(block.getLocation().add(.5,.5,.5),ItemDisplay.class);display.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);var transform=display.getTransformation();transform.getScale().set(new Vector3f(1.002f));display.setTransformation(transform);display.getPersistentDataContainer().set(ownerKey,PersistentDataType.STRING,pos(block));entity=display;sign.getPersistentDataContainer().set(displayKey,PersistentDataType.STRING,display.getUniqueId().toString());sign.update(false,false);
        }
        var display=(ItemDisplay)entity;var key=Key.key("farmstead_feast:"+name+"_"+variant);if(!key.equals(display.getItemStack().getData(DataComponentTypes.ITEM_MODEL))){var item=new ItemStack(Material.BARRIER);item.setData(DataComponentTypes.ITEM_MODEL,key);display.setItemStack(item);}
        float yaw=wall?switch(((org.bukkit.block.data.Directional)block.getBlockData()).getFacing()){case SOUTH->0;case WEST->90;case NORTH->180;default->270;}:state.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.ROTATION_16)*22.5f;display.setRotation(180+yaw,0);display.setBrightness(new Display.Brightness(block.getLightFromBlocks(),block.getLightFromSky()));
    }
    private void removeDisplays(Block block){for(var entity:block.getWorld().getNearbyEntities(block.getLocation().add(.5,.5,.5),.1,.1,.1))if(pos(block).equals(entity.getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING)))entity.remove();}
    private static <T> void reset(net.minecraft.world.item.ItemStack stack,net.minecraft.core.component.DataComponentType<T> key){var value=stack.getItem().components().get(key);if(value==null)stack.remove(key);else stack.set(key,value);}
    private ItemStack clean(ItemStack item){var nativeItem=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item);reset(nativeItem,net.minecraft.core.component.DataComponents.BLOCK_ENTITY_DATA);reset(nativeItem,net.minecraft.core.component.DataComponents.SIGN_TEXT_FRONT);reset(nativeItem,net.minecraft.core.component.DataComponents.SIGN_TEXT_BACK);reset(nativeItem,net.minecraft.core.component.DataComponents.WAXED);return org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(nativeItem.copyWithCount(1));}
    private ItemStack item(Sign sign){var bytes=sign.getPersistentDataContainer().get(itemKey,PersistentDataType.BYTE_ARRAY);if(bytes!=null)try{return clean(ItemStack.deserializeBytes(bytes));}catch(IllegalArgumentException error){plugin.getLogger().warning("Invalid saved canvas-sign item at "+pos(sign.getBlock())+"; retaining canonical sign identity");}return plugin.item("farmstead_feast:"+kind(sign));}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void drops(BlockDropItemEvent event){if(!(event.getBlockState() instanceof Sign sign)||!owned(sign))return;var item=item(sign);for(var entity:event.getItems())if(entity.getItemStack().getType()==item.getType()){entity.setItemStack(item);break;}removeDisplays(event.getBlock());loaded.remove(pos(event.getBlock()));}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void brokenByBlock(io.papermc.paper.event.block.BlockBreakBlockEvent event){if(event.getBlock().getState() instanceof Sign sign&&owned(sign)){var item=item(sign);for(int i=0;i<event.getDrops().size();i++)if(event.getDrops().get(i).getType()==item.getType()){event.getDrops().set(i,item);break;}}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void burn(BlockBurnEvent event){if(owned(event.getBlock().getState()))event.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(EntityExplodeEvent event){explode(event.blockList(),event.getYield());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(BlockExplodeEvent event){explode(event.blockList(),event.getYield());}
    private void explode(List<Block> affected,float chance){for(var iterator=affected.iterator();iterator.hasNext();){var block=iterator.next();if(!(block.getState() instanceof Sign sign)||!owned(sign))continue;var item=item(sign);iterator.remove();boolean water=block.getBlockData() instanceof org.bukkit.block.data.Waterlogged data&&data.isWaterlogged();removeDisplays(block);loaded.remove(pos(block));block.setType(water?Material.WATER:Material.AIR,false);if(Boolean.TRUE.equals(block.getWorld().getGameRuleValue(GameRule.DO_TILE_DROPS))&&Math.random()<chance)block.getWorld().dropItemNaturally(block.getLocation(),item);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickBlockEvent event){if(event.getBlock().getState() instanceof Sign sign&&owned(sign)){var item=item(sign);if(event.isIncludeData()){var nativeItem=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item);var source=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(event.getItem());copySignData(nativeItem,source,net.minecraft.core.component.DataComponents.BLOCK_ENTITY_DATA);copySignData(nativeItem,source,net.minecraft.core.component.DataComponents.SIGN_TEXT_FRONT);copySignData(nativeItem,source,net.minecraft.core.component.DataComponents.SIGN_TEXT_BACK);copySignData(nativeItem,source,net.minecraft.core.component.DataComponents.WAXED);item=org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(nativeItem);}event.setCancelled(true);Crates.pickItem(event.getPlayer(),item,event.getTargetSlot());}}
    private static <T> void copySignData(net.minecraft.world.item.ItemStack target,net.minecraft.world.item.ItemStack source,net.minecraft.core.component.DataComponentType<T> key){var value=source.get(key);if(value!=null)target.set(key,value);}
    @EventHandler public void loaded(ChunkLoadEvent event){load(event.getChunk());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void unloaded(ChunkUnloadEvent event){loaded.values().removeIf(block->block.getChunk().equals(event.getChunk()));}
    @EventHandler public void entitiesLoaded(EntitiesLoadEvent event){for(var entity:event.getEntities()){String owner=entity.getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);var block=owner==null?null:loaded.get(owner);if(block!=null&&block.getState() instanceof Sign sign&&!entity.getUniqueId().toString().equals(sign.getPersistentDataContainer().get(displayKey,PersistentDataType.STRING)))entity.remove();}}
}
