package io.farmsteadfeast;

import com.google.gson.JsonObject;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import java.util.*;

/** Original colony ages and harvests, with native non-colliding mushroom backing. */
final class Colonies implements Listener {
    private final FarmsteadFeast plugin;
    private final Crates blocks;
    private final JsonObject states;
    private final NamespacedKey ageKey;
    Colonies(FarmsteadFeast plugin,Crates blocks,JsonObject spec){this.plugin=plugin;this.blocks=blocks;states=spec.getAsJsonObject("states");ageKey=new NamespacedKey(plugin,"colony_age");}
    boolean isColony(Block block){return states.has(Objects.toString(blocks.kind(block),""));}
    private boolean berry(Block block){return "gearo_berry".equals(blocks.kind(block));}
    private int maxAge(Block block){return berry(block)?4:succulent(block)?2:3;}
    private boolean succulent(Block block){return "chorus_succulent".equals(blocks.kind(block));}
    private ItemStack produce(Block block,int count){return berry(block)?plugin.item("farmstead_feast:gearo_berry").asQuantity(count):succulent(block)?plugin.item("farmstead_feast:chorus_succulent").asQuantity(count):new ItemStack(mushroom(block),count);}
    private int harvestCount(Block block){return berry(block)?(age(block)==4?2+new Random().nextInt(2):age(block)==3?1:0):age(block)+(succulent(block)?1:2);}
    private boolean succulentFloor(Block block){var level=((CraftWorld)block.getWorld()).getHandle();var at=new BlockPos(block.getX(),block.getY()-1,block.getZ());var floor=level.getBlockState(at);return !floor.getCollisionShape(level,at).getFaceShape(net.minecraft.core.Direction.UP).isEmpty()||floor.isFaceSturdy(level,at,net.minecraft.core.Direction.UP);}
    int age(Block block){var display=blocks.display(block);return display==null?0:Math.clamp(display.getPersistentDataContainer().getOrDefault(ageKey,PersistentDataType.INTEGER,0),0,maxAge(block));}
    private Material mushroom(Block block){return "red_mushroom_colony".equals(blocks.kind(block))?Material.RED_MUSHROOM:Material.BROWN_MUSHROOM;}
    boolean canSurvive(Block block){
        var floor=block.getRelative(BlockFace.DOWN);if(berry(block))return Tag.DIRT.isTagged(floor.getType())||"rich_soil".equals(blocks.kind(floor));if(succulent(block))return succulentFloor(block);String own=blocks.kind(floor);
        if("organic_compost".equals(own)||"rich_soil".equals(own)||Tag.MUSHROOM_GROW_BLOCK.isTagged(floor.getType()))return true;
        var level=((CraftWorld)block.getWorld()).getHandle();var at=new BlockPos(block.getX(),block.getY(),block.getZ());
        return level.getRawBrightness(at,0)<13&&level.getBlockState(at.below()).isSolidRender();
    }
    boolean convert(Block block){
        if(isColony(block)||!"rich_soil".equals(blocks.kind(block.getRelative(BlockFace.DOWN))))return false;
        String name=switch(block.getType()){case BROWN_MUSHROOM->"brown_mushroom_colony";case RED_MUSHROOM->"red_mushroom_colony";default->null;};
        if(name==null)return false;
        blocks.create(block,name,plugin.item("farmstead_feast:"+name),BlockFace.UP,false);setAge(block,0);return true;
    }
    void randomTick(Block block,RandomSource random){if(berry(block)){if(age(block)<4&&block.getRelative(BlockFace.UP).getLightLevel()>=9&&random.nextInt(5)==0)setAge(block,age(block)+1);return;}if(isColony(block)&&!succulent(block)&&age(block)<3&&"rich_soil".equals(blocks.kind(block.getRelative(BlockFace.DOWN)))&&random.nextInt(4)==0)setAge(block,age(block)+1);}
    void setAge(Block block,int age){var display=blocks.display(block);if(display==null||!isColony(block))throw new IllegalArgumentException("Not a colony: "+block);display.getPersistentDataContainer().set(ageKey,PersistentDataType.INTEGER,Math.clamp(age,0,maxAge(block)));render(block);}
    void render(Block block){
        if(!isColony(block))return;var display=blocks.display(block);int age=age(block);
        var variant=states.getAsJsonObject(blocks.kind(block)).getAsJsonObject("variants").getAsJsonObject("age="+age);
        var shown=display.getItemStack();var model=Key.key(variant.get("model").getAsString());
        if(!model.equals(shown.getData(DataComponentTypes.ITEM_MODEL))){shown.setData(DataComponentTypes.ITEM_MODEL,model);display.setItemStack(shown);}
        Interaction hit=null;for(var passenger:display.getPassengers())if(passenger instanceof Interaction interaction){hit=interaction;break;}
        if(hit==null){hit=block.getWorld().spawn(display.getLocation(),Interaction.class);hit.addScoreboardTag("farmstead_feast.colony_interaction");hit.setResponsive(true);display.addPassenger(hit);}
        hit.setInteractionWidth(berry(block)?(age==0?.625f:.875f):succulent(block)?.75f:.5f+age*.125f);hit.setInteractionHeight(berry(block)?(age==0?.5f:1f):succulent(block)?.375f:.5f+age*.125f);
    }
    private Block owner(Entity entity){if(entity.getScoreboardTags().contains("farmstead_feast.colony_interaction")&&entity.getVehicle() instanceof ItemDisplay display){var block=display.getLocation().getBlock();if(isColony(block)&&blocks.display(block).equals(display))return block;}return null;}
    private boolean knife(ItemStack stack){if(stack==null||stack.isEmpty())return false;var data=CraftItemStack.asNMSCopy(stack).get(net.minecraft.core.component.DataComponents.CUSTOM_DATA);return data!=null&&data.copyTag().getCompoundOrEmpty("cnk").getBooleanOr("knife",false);}
    private boolean handled(ItemStack held){return held!=null&&(held.getType()==Material.BONE_MEAL||held.getType()==Material.SHEARS||knife(held));}
    boolean use(Block block,Player player,EquipmentSlot slot){
        if(!isColony(block))return false;var held=player.getInventory().getItem(slot);int age=age(block);
        if(berry(block)){
            if(held.getType()==Material.BONE_MEAL&&age<4){setAge(block,age+1);if(player.getGameMode()!=GameMode.CREATIVE)held.subtract(1);return true;}
            if(age==4){setAge(block,2);block.getWorld().dropItemNaturally(block.getLocation().add(.5,.3,.5),produce(block,1+new Random().nextInt(2)));block.getWorld().playSound(block.getLocation(),Sound.BLOCK_SWEET_BERRY_BUSH_PICK_BERRIES,SoundCategory.BLOCKS,1,1);return true;}
            return false;
        }
        if(succulent(block)){
            boolean add=plugin.isItem(held,"farmstead_feast:chorus_succulent")&&age<2;
            boolean grow=held.getType()==Material.BONE_MEAL&&block.getRelative(BlockFace.DOWN).getType()==Material.END_STONE&&age<2;
            if(add||grow){setAge(block,add?age+1:2);if(player.getGameMode()!=GameMode.CREATIVE)held.subtract(1);return true;}
            return held.getType()==Material.BONE_MEAL;
        }
        if(held.getType()==Material.BONE_MEAL){
            if(age<3){var random=((CraftWorld)block.getWorld()).getHandle().getRandom();setAge(block,age+1+random.nextInt(2));if(player.getGameMode()!=GameMode.CREATIVE)held.subtract(1);block.getWorld().spawnParticle(Particle.HAPPY_VILLAGER,block.getLocation().add(.5,.4,.5),15,.35,.3,.35);}
            return true;
        }
        if(age==0||!handled(held))return false;
        boolean shears=held.getType()==Material.SHEARS;var drop=new ItemStack(mushroom(block),shears?1:age);setAge(block,shears?age-1:0);
        block.getWorld().dropItemNaturally(block.getLocation().add(.5,.3,.5),drop);
        block.getWorld().playSound(block.getLocation(),shears?Sound.ENTITY_SHEEP_SHEAR:Sound.BLOCK_GRASS_BREAK,SoundCategory.BLOCKS,1,1);
        block.getWorld().spawnParticle(Particle.BLOCK,block.getLocation().add(.5,.5,.5),shears?3:10,.1,.1,.1,.001,block.getBlockData());
        var nativePlayer=((CraftPlayer)player).getHandle();var hand=slot==EquipmentSlot.HAND?InteractionHand.MAIN_HAND:InteractionHand.OFF_HAND;nativePlayer.getItemInHand(hand).hurtAndBreak(1,nativePlayer,hand);return true;
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false) public void interact(PlayerInteractEvent e){
        var block=e.getClickedBlock();if(block==null||!isColony(block)||e.getAction()!=Action.RIGHT_CLICK_BLOCK||e.useItemInHand()==Event.Result.DENY||e.useInteractedBlock()==Event.Result.DENY)return;
        if(use(block,e.getPlayer(),e.getHand()))e.setCancelled(true);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void interact(PlayerInteractEntityEvent e){
        var block=owner(e.getRightClicked());if(block==null)return;e.setCancelled(true);
        var player=((CraftPlayer)e.getPlayer()).getHandle();var hand=e.getHand()==EquipmentSlot.HAND?InteractionHand.MAIN_HAND:InteractionHand.OFF_HAND;
        var at=new BlockPos(block.getX(),block.getY(),block.getZ());int age=age(block);double edge=berry(block)?(age==0?3:1)/16.0:(4-age)/16.0;
        var shape=net.minecraft.world.phys.shapes.Shapes.box(edge,0,edge,1-edge,berry(block)?(age==0?.5:1):.5+age*.125,1-edge);
        var start=player.getEyePosition();var hit=shape.clip(start,start.add(player.getViewVector(1).scale(player.blockInteractionRange())),at);if(hit==null)return;
        if(handled(e.getPlayer().getInventory().getItem(e.getHand()))||succulent(block)||berry(block)){
            var event=new PlayerInteractEvent(e.getPlayer(),Action.RIGHT_CLICK_BLOCK,e.getPlayer().getInventory().getItem(e.getHand()),block,BlockFace.valueOf(hit.getDirection().name()),e.getHand());
            Bukkit.getPluginManager().callEvent(event);
        }else player.gameMode.useItemOn(player,player.level(),player.getItemInHand(hand),hand,hit);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void attack(io.papermc.paper.event.player.PrePlayerAttackEntityEvent e){var block=owner(e.getAttacked());if(block!=null){e.setCancelled(true);e.getPlayer().breakBlock(block);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void spread(BlockSpreadEvent e){if(isColony(e.getSource()))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void physics(BlockPhysicsEvent e){
        var block=e.getBlock();boolean colony=isColony(block);boolean ordinary=block.getType()==Material.BROWN_MUSHROOM||block.getType()==Material.RED_MUSHROOM;
        if(!colony&&!ordinary)return;
        if(canSurvive(block)){if(colony||blocks.kind(block.getRelative(BlockFace.DOWN))!=null)e.setCancelled(true);}
        else if(colony){e.setCancelled(true);drop(block,harvestCount(block));blocks.forget(block);block.setType(Material.AIR,false);}
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void build(BlockCanBuildEvent e){
        var player=e.getPlayer();if(player==null)return;var held=player.getInventory().getItem(e.getHand());
        if(plugin.isItem(held,"farmstead_feast:gearo_berry")){var floor=e.getBlock().getRelative(BlockFace.DOWN);e.setBuildable(Tag.DIRT.isTagged(floor.getType())||"rich_soil".equals(blocks.kind(floor)));return;}
        if(plugin.isItem(held,"farmstead_feast:chorus_succulent")){if(!succulentFloor(e.getBlock()))e.setBuildable(false);return;}
        boolean colony=states.keySet().stream().anyMatch(name->plugin.isItem(held,"farmstead_feast:"+name));
        if(colony&&!canSurvive(e.getBlock()))e.setBuildable(false);
        else if((colony||e.getBlockData().getMaterial()==Material.BROWN_MUSHROOM||e.getBlockData().getMaterial()==Material.RED_MUSHROOM)&&canSurvive(e.getBlock())&&Set.of("rich_soil","organic_compost").contains(Objects.toString(blocks.kind(e.getBlock().getRelative(BlockFace.DOWN)),"")))e.setBuildable(true);
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void placed(BlockPlaceEvent e){if(isColony(e.getBlockPlaced()))setAge(e.getBlockPlaced(),0);}
    private void drop(Block block,int count){if(count>0&&Boolean.TRUE.equals(block.getWorld().getGameRuleValue(GameRule.DO_TILE_DROPS)))block.getWorld().dropItemNaturally(block.getLocation().add(.5,.2,.5),produce(block,count));}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void brokenByBlock(io.papermc.paper.event.block.BlockBreakBlockEvent event){var block=event.getBlock();if(isColony(block)){event.getDrops().clear();int count=harvestCount(block);if(count>0)event.getDrops().add(produce(block,count));blocks.forget(block);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void dropped(BlockDropItemEvent e){
        var block=e.getBlock();if(!isColony(block))return;
        int count=harvestCount(block);if(berry(block)&&age(block)==4){int fortune=e.getPlayer().getInventory().getItemInMainHand().getEnchantmentLevel(org.bukkit.enchantments.Enchantment.FORTUNE);count+=new Random().nextInt(fortune+1);}
        if(count==0){for(var item:e.getItems())item.remove();blocks.forget(block);return;}
        var result=!berry(block)&&age(block)==3&&e.getPlayer().getInventory().getItemInMainHand().getType()==Material.SHEARS?blocks.original(blocks.display(block)):produce(block,count);
        if(!e.getItems().isEmpty()){e.getItems().getFirst().setItemStack(result);for(int i=1;i<e.getItems().size();i++)e.getItems().get(i).remove();}
        blocks.forget(block);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(EntityExplodeEvent e){explosion(e.blockList(),e.getYield());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(BlockExplodeEvent e){explosion(e.blockList(),e.getYield());}
    private void explosion(List<Block> list,float yield){for(var iterator=list.iterator();iterator.hasNext();){var block=iterator.next();if(!isColony(block))continue;int count=0;var random=((CraftWorld)block.getWorld()).getHandle().getRandom();for(int i=0;i<harvestCount(block);i++)if(random.nextFloat()<yield)count++;drop(block,count);iterator.remove();blocks.forget(block);block.setType(Material.AIR,false);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickEntityEvent e){var block=owner(e.getEntity());if(block==null)return;e.setCancelled(true);Crates.pickItem(e.getPlayer(),produce(block,1),e.getTargetSlot());}

}
