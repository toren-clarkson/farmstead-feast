package io.farmsteadfeast;

import com.google.gson.JsonObject;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.persistence.PersistentDataType;
import java.util.*;

/** Original flat decorations; paired mats own one drop across both blocks. */
final class Mats implements Listener {
    static final Set<String> NAMES=Set.of("canvas_rug","full_tatami_mat","half_tatami_mat");
    private final FarmsteadFeast plugin;
    private final Crates blocks;
    private final JsonObject states;
    private final NamespacedKey faceKey,partKey;
    Mats(FarmsteadFeast plugin,Crates blocks,JsonObject spec){this.plugin=plugin;this.blocks=blocks;states=spec.getAsJsonObject("states");faceKey=new NamespacedKey(plugin,"mat_face");partKey=new NamespacedKey(plugin,"mat_part");}
    void start(){for(var display:blocks.anchors(NAMES))render(display);}
    @EventHandler public void loaded(org.bukkit.event.world.EntitiesLoadEvent event){for(var entity:event.getEntities())if(entity instanceof ItemDisplay display&&isMat(display.getLocation().getBlock()))render(display);}
    private boolean isMat(Block block){return NAMES.contains(Objects.toString(blocks.kind(block),""));}
    private boolean full(Block block){return "full_tatami_mat".equals(blocks.kind(block));}
    private BlockFace face(ItemDisplay display){return BlockFace.valueOf(display.getPersistentDataContainer().getOrDefault(faceKey,PersistentDataType.STRING,"NORTH"));}
    private String part(ItemDisplay display){return display.getPersistentDataContainer().getOrDefault(partKey,PersistentDataType.STRING,"foot");}
    private Block partner(Block block){var display=blocks.display(block);return block.getRelative(part(display).equals("foot")?face(display):face(display).getOppositeFace());}
    private boolean paired(Block block,Block other){return full(block)&&full(other)&&face(blocks.display(block))==face(blocks.display(other))&&!part(blocks.display(block)).equals(part(blocks.display(other)));}
    private void render(ItemDisplay display){
        String name=blocks.kind(display.getLocation().getBlock());var variant=states.getAsJsonObject(name).getAsJsonObject("variants");
        String key=name.equals("canvas_rug")?"":"facing="+face(display).name().toLowerCase(Locale.ROOT)+(name.equals("full_tatami_mat")?",part="+part(display):"");
        var model=variant.getAsJsonObject(key);var item=display.getItemStack();var id=Key.key(model.get("model").getAsString());if(!id.equals(item.getData(DataComponentTypes.ITEM_MODEL))){item.setData(DataComponentTypes.ITEM_MODEL,id);display.setItemStack(item);}display.setRotation(180+(model.has("y")?model.get("y").getAsFloat():0),0);
    }
    private void create(Block block,String name,org.bukkit.inventory.ItemStack item,BlockFace face,String part){var display=blocks.create(block,name,item,BlockFace.UP,false);display.getPersistentDataContainer().set(faceKey,PersistentDataType.STRING,face.name());display.getPersistentDataContainer().set(partKey,PersistentDataType.STRING,part);render(display);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void place(BlockPlaceEvent event){
        if(event instanceof BlockMultiPlaceEvent||!event.canBuild())return;String name=NAMES.stream().filter(kind->plugin.isItem(event.getItemInHand(),"farmstead_feast:"+kind)).findFirst().orElse(null);if(name==null)return;
        var block=event.getBlockPlaced();var facing=event.getPlayer().getFacing();
        if(!name.equals("canvas_rug")&&block.getRelative(BlockFace.DOWN).getType().isAir()){event.setCancelled(true);return;}
        if(name.equals("full_tatami_mat")){
            var head=block.getRelative(facing);var nativeLevel=((org.bukkit.craftbukkit.CraftWorld)head.getWorld()).getHandle();var at=new net.minecraft.core.BlockPos(head.getX(),head.getY(),head.getZ());
            if(!nativeLevel.getBlockState(at).canBeReplaced()||head.getRelative(BlockFace.DOWN).getType().isAir()){event.setCancelled(true);return;}
            var previous=head.getState();head.setType(Material.WHITE_CARPET,false);
            var multi=new BlockMultiPlaceEvent(List.of(event.getBlockReplacedState(),previous),event.getBlockAgainst(),event.getItemInHand(),event.getPlayer(),true,event.getHand());Bukkit.getPluginManager().callEvent(multi);
            if(multi.isCancelled()||!multi.canBuild()){previous.update(true,false);event.setCancelled(true);return;}
            create(head,name,event.getItemInHand(),facing,"head");create(block,name,event.getItemInHand(),facing,"foot");
        }else create(block,name,event.getItemInHand(),facing.getOppositeFace(),"foot");
    }
    private void remove(Block block,boolean drop,float chance){
        if(!isMat(block))return;var item=blocks.original(blocks.display(block));
        if(full(block)){var other=partner(block);if(paired(block,other)){blocks.forget(other);other.setType(Material.AIR,false);}}
        blocks.forget(block);block.setType(Material.AIR,false);
        if(drop&&Boolean.TRUE.equals(block.getWorld().getGameRuleValue(GameRule.DO_TILE_DROPS))&&Math.random()<chance)block.getWorld().dropItemNaturally(block.getLocation().add(.5,.1,.5),item);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void broken(BlockBreakEvent event){if(!isMat(event.getBlock()))return;event.setDropItems(false);remove(event.getBlock(),event.getPlayer().getGameMode()!=GameMode.CREATIVE,1);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void physics(BlockPhysicsEvent event){
        var block=event.getBlock();if(!isMat(block))return;
        if("canvas_rug".equals(blocks.kind(block))){event.setCancelled(true);return;}
        if(block.getRelative(BlockFace.DOWN).getType().isAir()||(full(block)&&!paired(block,partner(block)))){event.setCancelled(true);remove(block,true,1);}
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void pushed(BlockPistonExtendEvent event){piston(event.getBlocks());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void pulled(BlockPistonRetractEvent event){piston(event.getBlocks());}
    private void piston(List<Block> moving){for(var block:moving)if(isMat(block))remove(block,true,1);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void exploded(EntityExplodeEvent event){explode(event.blockList(),event.getYield());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void exploded(BlockExplodeEvent event){explode(event.blockList(),event.getYield());}
    private void explode(List<Block> affected,float chance){for(var iterator=affected.iterator();iterator.hasNext();){var block=iterator.next();if(isMat(block)){iterator.remove();remove(block,true,chance);}}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void replaced(BlockFromToEvent event){if(isMat(event.getToBlock()))remove(event.getToBlock(),true,1);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickBlockEvent event){if(isMat(event.getBlock())){event.setCancelled(true);Crates.pickItem(event.getPlayer(),blocks.original(blocks.display(event.getBlock())),event.getTargetSlot());}}
}
