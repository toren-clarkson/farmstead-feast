package io.farmsteadfeast;

import com.google.gson.JsonObject;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.util.BoundingBox;
import org.joml.Quaternionf;
import java.util.*;

/** Native persistent storage with the requested upward dropped-item collection. */
final class Baskets implements Listener {
    static final Set<String> NAMES=Set.of("wooden_basket","bamboo_basket");
    private final FarmsteadFeast plugin;
    private final Crates blocks;
    private final JsonObject states;
    private final NamespacedKey faceKey,cooldownKey;
    private int clock;
    Baskets(FarmsteadFeast plugin,Crates blocks,JsonObject spec){this.plugin=plugin;this.blocks=blocks;states=spec.getAsJsonObject("states");faceKey=new NamespacedKey(plugin,"basket_face");cooldownKey=new NamespacedKey(plugin,"basket_cooldown");}
    void start(){for(var display:blocks.anchors(NAMES))render(display);Bukkit.getScheduler().runTaskTimer(plugin,this::tick,1,1);}
    @EventHandler public void loaded(org.bukkit.event.world.EntitiesLoadEvent event){for(var entity:event.getEntities())if(entity instanceof ItemDisplay display&&owned(display.getLocation().getBlock()))render(display);}
    private boolean owned(Block block){return NAMES.contains(Objects.toString(blocks.kind(block),""));}
    private BlockFace facing(ItemDisplay display){return BlockFace.UP;}
    private void single(Block block){if(block.getBlockData() instanceof org.bukkit.block.data.type.Chest data&&data.getType()!=org.bukkit.block.data.type.Chest.Type.SINGLE){data.setType(org.bukkit.block.data.type.Chest.Type.SINGLE);block.setBlockData(data,false);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void placed(BlockPlaceEvent event){
        if(!event.canBuild())return;String name=NAMES.stream().filter(value->plugin.isItem(event.getItemInHand(),"farmstead_feast:"+value)).findFirst().orElse(null);
        if(name==null){separate(event.getBlockPlaced());return;}
        var block=event.getBlockPlaced();boolean water=event.getBlockReplacedState().getType()==Material.WATER;
        if(event.getBlockReplacedState().getBlockData() instanceof org.bukkit.block.data.Waterlogged wet)water|=wet.isWaterlogged();
        var display=blocks.create(block,name,event.getItemInHand(),BlockFace.UP,false);BlockFace face=BlockFace.UP;
        display.getPersistentDataContainer().set(faceKey,PersistentDataType.STRING,face.name());var data=(org.bukkit.block.data.type.Chest)block.getBlockData();data.setType(org.bukkit.block.data.type.Chest.Type.SINGLE);data.setWaterlogged(water);block.setBlockData(data,false);
        var chest=(Chest)block.getState();var custom=event.getItemInHand().getData(DataComponentTypes.CUSTOM_NAME);chest.customName(custom==null?Component.translatable("container.farmstead_feast.basket"):custom);chest.update(false,false);render(display);separate(block);
    }
    private void separate(Block block){
        if(owned(block)){single(block);return;}
        if(block.getBlockData() instanceof org.bukkit.block.data.type.Chest data&&data.getType()!=org.bukkit.block.data.type.Chest.Type.SINGLE){
            var state=((org.bukkit.craftbukkit.block.data.CraftBlockData)data).getState();var direction=net.minecraft.world.level.block.ChestBlock.getConnectedDirection(state);
            if(owned(block.getRelative(BlockFace.valueOf(direction.name()))))single(block);
        }
    }
    private void render(ItemDisplay display){
        display.getPersistentDataContainer().set(faceKey,PersistentDataType.STRING,"UP");
        var block=display.getLocation().getBlock();if(!owned(block))return;single(block);var model=states.getAsJsonObject(blocks.kind(block)).getAsJsonObject("variants").getAsJsonObject("facing="+facing(display).name().toLowerCase(Locale.ROOT));
        var item=display.getItemStack();var key=Key.key(model.get("model").getAsString());if(!key.equals(item.getData(DataComponentTypes.ITEM_MODEL))){item.setData(DataComponentTypes.ITEM_MODEL,key);display.setItemStack(item);}
        float pitch=model.has("x")?model.get("x").getAsFloat():0;var transform=display.getTransformation();transform.getLeftRotation().set(new Quaternionf().rotationX(pitch==180?(float)Math.PI:0));display.setTransformation(transform);display.setRotation(180+(model.has("y")?model.get("y").getAsFloat():0),pitch==180?0:pitch);
        if(display.getPassengers().stream().noneMatch(entity->entity instanceof Interaction)){
            var hit=block.getWorld().spawn(display.getLocation(),Interaction.class);hit.addScoreboardTag("farmstead_feast.basket_interaction");hit.setInteractionWidth(1);hit.setInteractionHeight(1);hit.setResponsive(true);display.addPassenger(hit);
        }
        display.addScoreboardTag("farmstead_feast.hidden_backing");plugin.hidePlant(display);
    }
    private BoundingBox area(Block block,BlockFace face){return new BoundingBox(block.getX()+Math.min(0,face.getModX()),block.getY()+Math.min(0,face.getModY()),block.getZ()+Math.min(0,face.getModZ()),block.getX()+1+Math.max(0,face.getModX()),block.getY()+1+Math.max(0,face.getModY()),block.getZ()+1+Math.max(0,face.getModZ()));}
    private ItemStack insert(Inventory inventory,ItemStack stack){
        for(int slot=0;slot<inventory.getSize()&&!stack.isEmpty();slot++){
            var current=inventory.getItem(slot);int limit=Math.min(inventory.getMaxStackSize(),stack.getMaxStackSize());
            if(current==null||current.isEmpty()){int count=Math.min(limit,stack.getAmount());inventory.setItem(slot,stack.asQuantity(count));stack.subtract(count);}
            else if(current.isSimilar(stack)&&current.getAmount()<limit){int count=Math.min(limit-current.getAmount(),stack.getAmount());current.add(count);inventory.setItem(slot,current);stack.subtract(count);}
        }return stack;
    }
    private void tick(){clock++;for(var display:blocks.anchors(NAMES)){
        var block=display.getLocation().getBlock();if(!display.isValid()||block.getType()!=Material.CHEST)continue;
        int oldCooldown=display.getPersistentDataContainer().getOrDefault(cooldownKey,PersistentDataType.INTEGER,0);int cooldown=Math.max(0,oldCooldown-1);if(oldCooldown>0)display.getPersistentDataContainer().set(cooldownKey,PersistentDataType.INTEGER,cooldown);if(cooldown>0||block.isBlockIndirectlyPowered()||block.isBlockPowered())continue;
        var nearby=block.getWorld().getNearbyEntities(area(block,facing(display)),entity->entity instanceof Item&&!entity.isDead());if(nearby.isEmpty())continue;
        var chest=(Chest)block.getState();
        var inventory=chest.getBlockInventory();if(Arrays.stream(inventory.getContents()).allMatch(item->item!=null&&!item.isEmpty()&&item.getAmount()>=item.getMaxStackSize()))continue;
        for(var entity:nearby)if(entity instanceof Item item&&!item.isDead()){
            var event=new InventoryPickupItemEvent(inventory,item);Bukkit.getPluginManager().callEvent(event);if(event.isCancelled())continue;
            var remainder=insert(inventory,item.getItemStack().clone());if(remainder.isEmpty()){item.remove();display.getPersistentDataContainer().set(cooldownKey,PersistentDataType.INTEGER,8);break;}item.setItemStack(remainder);
        }
    }}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void transfer(InventoryMoveItemEvent event){var location=event.getDestination().getLocation();if(location!=null&&owned(location.getBlock())&&event.getDestination().isEmpty())blocks.display(location.getBlock()).getPersistentDataContainer().set(cooldownKey,PersistentDataType.INTEGER,8);}
    private Block owner(Entity entity){if(entity.getScoreboardTags().contains("farmstead_feast.basket_interaction")&&entity.getVehicle() instanceof ItemDisplay display){var block=display.getLocation().getBlock();if(owned(block)&&blocks.display(block).equals(display))return block;}return null;}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void interact(PlayerInteractEntityEvent event){
        var block=owner(event.getRightClicked());if(block==null)return;event.setCancelled(true);var player=((org.bukkit.craftbukkit.entity.CraftPlayer)event.getPlayer()).getHandle();var start=player.getEyePosition();var at=new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ());var hit=net.minecraft.world.phys.shapes.Shapes.block().clip(start,start.add(player.getViewVector(1).scale(player.blockInteractionRange())),at);if(hit==null)return;
        var hand=event.getHand()==EquipmentSlot.HAND?net.minecraft.world.InteractionHand.MAIN_HAND:net.minecraft.world.InteractionHand.OFF_HAND;
        if(event.getPlayer().isSneaking()&&!event.getPlayer().getInventory().getItem(event.getHand()).isEmpty())player.gameMode.useItemOn(player,player.level(),player.getItemInHand(hand),hand,hit);
        else{var action=new PlayerInteractEvent(event.getPlayer(),Action.RIGHT_CLICK_BLOCK,event.getPlayer().getInventory().getItem(event.getHand()),block,BlockFace.valueOf(hit.getDirection().name()),event.getHand());Bukkit.getPluginManager().callEvent(action);}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false) public void interact(PlayerInteractEvent event){if(event.getAction()!=Action.RIGHT_CLICK_BLOCK||event.getClickedBlock()==null||!owned(event.getClickedBlock())||event.useInteractedBlock()==Event.Result.DENY)return;if(event.getPlayer().isSneaking()&&event.getItem()!=null&&!event.getItem().isEmpty())return;event.setCancelled(true);event.getPlayer().openInventory(((Chest)event.getClickedBlock().getState()).getBlockInventory());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void attack(io.papermc.paper.event.player.PrePlayerAttackEntityEvent event){var block=owner(event.getAttacked());if(block!=null){event.setCancelled(true);event.getPlayer().breakBlock(block);}}
    private void remove(Block block,boolean drop,float chance){
        if(!owned(block)||!(block.getState() instanceof Chest chest))return;var item=blocks.original(blocks.display(block));var contents=chest.getBlockInventory().getContents();chest.getBlockInventory().clear();for(var viewer:List.copyOf(chest.getBlockInventory().getViewers()))viewer.closeInventory();boolean water=((org.bukkit.block.data.Waterlogged)block.getBlockData()).isWaterlogged();blocks.forget(block);block.setType(water?Material.WATER:Material.AIR,false);
        for(var stack:contents)if(stack!=null&&!stack.isEmpty())block.getWorld().dropItemNaturally(block.getLocation(),stack);
        if(drop&&Boolean.TRUE.equals(block.getWorld().getGameRuleValue(GameRule.DO_TILE_DROPS))&&Math.random()<chance)block.getWorld().dropItemNaturally(block.getLocation(),item);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void broken(BlockBreakEvent event){if(owned(event.getBlock())){event.setDropItems(false);remove(event.getBlock(),event.getPlayer().getGameMode()!=GameMode.CREATIVE,1);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(EntityExplodeEvent event){explode(event.blockList(),event.getYield());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(BlockExplodeEvent event){explode(event.blockList(),event.getYield());}
    private void explode(List<Block> affected,float chance){for(var iterator=affected.iterator();iterator.hasNext();){var block=iterator.next();if(owned(block)){iterator.remove();remove(block,true,chance);}}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void physics(BlockPhysicsEvent event){if(owned(event.getBlock())){event.setCancelled(true);single(event.getBlock());}else separate(event.getBlock());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickBlockEvent event){if(owned(event.getBlock())){event.setCancelled(true);Crates.pickItem(event.getPlayer(),blocks.original(blocks.display(event.getBlock())),event.getTargetSlot());}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickEntityEvent event){var block=owner(event.getEntity());if(block!=null){event.setCancelled(true);Crates.pickItem(event.getPlayer(),blocks.original(blocks.display(block)),event.getTargetSlot());}}
}
