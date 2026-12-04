package io.farmsteadfeast;

import com.destroystokyo.paper.event.entity.EntityAddToWorldEvent;
import com.destroystokyo.paper.event.entity.EntityRemoveFromWorldEvent;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.block.data.type.Farmland;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.craftbukkit.entity.CraftEntity;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.world.EntitiesLoadEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import java.util.*;

/** Original tomato stages and rope growth behind the canonical CNK crop interfaces. */
final class Tomatoes implements Listener {
    static final String HANGING="farmstead_feast.tomato_on_rope",CLIMB="farmstead_feast.tomato_climb";
    private record Position(UUID world,int x,int y,int z){}
    private record Section(World world,int x,int y,int z){}
    private final FarmsteadFeast plugin;
    private final Crates blocks;
    private final Ropes ropes;
    private final NamespacedKey ropeKey;
    private final Map<UUID,ItemDisplay> crops=new HashMap<>();
    private final Map<Position,ItemDisplay> positions=new HashMap<>();
    private final Map<Position,ItemStack> planting=new HashMap<>();
    private final Map<Section,Map<Integer,ItemDisplay>> sections=new HashMap<>();
    private boolean dirty=true;
    private int clock;
    Tomatoes(FarmsteadFeast plugin,Crates blocks,Ropes ropes){this.plugin=plugin;this.blocks=blocks;this.ropes=ropes;ropeKey=new NamespacedKey(plugin,"tomato_original_rope");}
    private Position position(Block block){return new Position(block.getWorld().getUID(),block.getX(),block.getY(),block.getZ());}
    private boolean hanging(ItemDisplay crop){return crop.getScoreboardTags().contains(HANGING);}
    ItemDisplay crop(Block block){var crop=positions.get(position(block));return crop!=null&&crop.isValid()&&block.getType()==Material.WHEAT?crop:null;}
    private int score(ItemDisplay crop,String name){var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective(name);return objective==null?0:objective.getScore(crop.getUniqueId().toString()).getScore();}
    int age(ItemDisplay crop){return Math.clamp(score(crop,"cnk.age"),0,7);}
    void setAge(ItemDisplay crop,int age){var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.age");if(objective==null)throw new IllegalStateException("Canonical tomato scoreboard missing");objective.getScore(crop.getUniqueId().toString()).setScore(Math.clamp(age,0,7));function(crop,"cnk:crops/tomato/tick");render(crop);}
    private void function(ItemDisplay crop,String name){if(crop.getScoreboardTags().contains("farmstead_feast.lantern_crop"))name=name.replace("cnk:crops/tomato/","farmstead_feast:trails_tales/crops/").replace("farmstead_feast:tomato/","farmstead_feast:trails_tales/tomato/");QuietCommands.run("execute as "+crop.getUniqueId()+" at @s run function "+name);}
    private void track(Entity entity){if(!(entity instanceof ItemDisplay crop)||!crop.getScoreboardTags().contains("cnk.tomato_crop"))return;var block=crop.getLocation().getBlock();var pending=planting.get(position(block));if(pending!=null){crop.addScoreboardTag(HANGING);crop.getPersistentDataContainer().set(ropeKey,PersistentDataType.BYTE_ARRAY,pending.serializeAsBytes());}crops.put(crop.getUniqueId(),crop);positions.put(position(block),crop);dirty=true;}
    void start(){for(var world:Bukkit.getWorlds())for(var crop:world.getEntitiesByClass(ItemDisplay.class))track(crop);Bukkit.getScheduler().runTaskTimer(plugin,this::tick,1,1);}
    void close(){var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.dummy");if(objective!=null)objective.getScore("$ff_tomato_native").setScore(0);crops.clear();positions.clear();sections.clear();planting.clear();}
    @EventHandler public void added(EntityAddToWorldEvent event){track(event.getEntity());}
    @EventHandler public void loaded(EntitiesLoadEvent event){for(var entity:event.getEntities())track(entity);}
    @EventHandler public void removed(EntityRemoveFromWorldEvent event){
        var crop=crops.remove(event.getEntity().getUniqueId());if(crop==null)return;positions.remove(position(crop.getLocation().getBlock()),crop);dirty=true;var reason=((CraftEntity)crop).getHandle().getRemovalReason();if(!hanging(crop)||reason==null||!reason.shouldDestroy())return;
        var original=plugin.item("farmstead_feast:rope");var bytes=crop.getPersistentDataContainer().get(ropeKey,PersistentDataType.BYTE_ARRAY);if(bytes!=null)try{original=ItemStack.deserializeBytes(bytes);}catch(IllegalArgumentException error){plugin.getLogger().warning("Invalid stored tomato rope at "+crop.getLocation()+"; retaining canonical rope");}
        ropes.restore(crop.getLocation().getBlock(),original);
    }
    private void rebuild(){sections.clear();for(var crop:crops.values())if(crop.isValid()){var block=crop.getLocation().getBlock();int local=(block.getX()&15)|((block.getZ()&15)<<4)|((block.getY()&15)<<8);sections.computeIfAbsent(new Section(block.getWorld(),block.getX()>>4,block.getY()>>4,block.getZ()>>4),key->new HashMap<>()).put(local,crop);}dirty=false;}
    private void tick(){
        var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.dummy");if(objective==null)return;objective.getScore("$ff_tomato_native").setScore(1);
        for(var crop:List.copyOf(crops.values()))if(crop.isValid()){
            if(crop.removeScoreboardTag(CLIMB))climb(crop);
            if(clock%5==0)render(crop);
        }
        if(dirty||clock++%20==0)rebuild();
        for(var entry:sections.entrySet()){
            var section=entry.getKey();if(!section.world().isChunkLoaded(section.x(),section.z()))continue;var level=((CraftWorld)section.world()).getHandle();if(!level.isPositionEntityTicking(new BlockPos(section.x()<<4,section.y()<<4,section.z()<<4)))continue;
            int speed=section.world().getGameRuleValue(GameRule.RANDOM_TICK_SPEED);for(int i=0;i<speed;i++){var crop=entry.getValue().get(level.getRandom().nextInt(4096));if(crop!=null&&crop.isValid())randomTick(crop,level.getRandom());}
        }
    }
    private boolean lit(Block block,int minimum){return ((CraftWorld)block.getWorld()).getHandle().getRawBrightness(new BlockPos(block.getX(),block.getY(),block.getZ()),0)>=minimum;}
    private boolean fruit(ItemDisplay crop){return crop!=null&&crop.getLocation().getBlock().getType()==Material.WHEAT&&(hanging(crop)||age(crop)>=4);}
    private boolean survives(ItemDisplay crop){var block=crop.getLocation().getBlock();if(hanging(crop)){var below=crop(block.getRelative(BlockFace.DOWN));return fruit(below)&&(lit(block,8)||((CraftWorld)block.getWorld()).getHandle().canSeeSky(new BlockPos(block.getX(),block.getY(),block.getZ())));}return block.getRelative(BlockFace.DOWN).getType()==Material.FARMLAND&&lit(block,8);}
    float buddingSpeed(ItemDisplay crop){
        var block=crop.getLocation().getBlock();float speed=1;for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++){var floor=block.getRelative(x,-1,z);float bonus=floor.getBlockData() instanceof Farmland data&&data.getMoisture()>0?3:1;if(x!=0||z!=0)bonus/=4;speed+=bonus;}
        boolean eastWest=budding(block.getRelative(BlockFace.WEST))||budding(block.getRelative(BlockFace.EAST)),northSouth=budding(block.getRelative(BlockFace.NORTH))||budding(block.getRelative(BlockFace.SOUTH));if(eastWest&&northSouth)speed/=2;else if(budding(block.getRelative(-1,0,-1))||budding(block.getRelative(1,0,-1))||budding(block.getRelative(1,0,1))||budding(block.getRelative(-1,0,1)))speed/=2;return speed;
    }
    private boolean budding(Block block){var crop=crop(block);return crop!=null&&!hanging(crop)&&age(crop)<4;}
    void randomTick(ItemDisplay crop,RandomSource random){
        var block=crop.getLocation().getBlock();if(block.getType()!=Material.WHEAT||!survives(crop)){function(crop,"cnk:crops/tomato/break");return;}if(!lit(block,9))return;int age=age(crop);if(age<4){if(random.nextInt((int)(25/buddingSpeed(crop))+1)==0)setAge(crop,age+1);}else{if(age<7&&random.nextInt(6)==0)setAge(crop,age+1);climb(crop);}
    }
    private void render(ItemDisplay crop){
        if(!crop.isValid())return;int age=age(crop);for(var passenger:crop.getPassengers())if(passenger instanceof Interaction hit){hit.setInteractionWidth(age<4?1:.75f);hit.setInteractionHeight(age<4?new float[]{.125f,.375f,.625f,.875f}[age]:1);}
    }
    boolean canBoost(ItemDisplay crop){if(age(crop)<7)return true;var at=crop.getLocation().getBlock();for(int i=0;i<2;i++){at=at.getRelative(BlockFace.UP);if(ropes.rope(at))return true;var next=crop(at);if(next==null||!hanging(next))return false;if(age(next)<7)return true;}return false;}
    boolean boost(Block block){var crop=crop(block);if(crop==null||!canBoost(crop))return false;function(crop,"farmstead_feast:tomato/bonemeal_worker");for(var current:List.copyOf(crops.values()))if(current.isValid()&&current.removeScoreboardTag(CLIMB))climb(current);block.getWorld().spawnParticle(Particle.HAPPY_VILLAGER,block.getLocation().add(.5,.5,.5),10,.3,.3,.3);return true;}
    void climb(ItemDisplay crop){
        if(!fruit(crop))return;var block=crop.getLocation().getBlock();var above=block.getRelative(BlockFace.UP);if(above.getY()>=block.getWorld().getMaxHeight()||!ropes.rope(above))return;int height=1;
        for(var below=crop(block.getRelative(BlockFace.DOWN));below!=null&&hanging(below)==hanging(crop)&&fruit(below);below=crop(below.getLocation().getBlock().getRelative(BlockFace.DOWN)))height++;
        if(height>=3)return;var original=blocks.original(blocks.display(above));blocks.forget(above);above.setType(Material.AIR,false);var key=position(above);planting.put(key,original);
        try{QuietCommands.run("execute in "+block.getWorld().getKey()+" positioned "+above.getX()+" "+above.getY()+" "+above.getZ()+" run function "+(crop.getScoreboardTags().contains("farmstead_feast.lantern_crop")?"farmstead_feast:trails_tales/seeds/place":"cnk:seeds/tomato/place"));var planted=crop(above);if(planted==null){ropes.restore(above,original);throw new IllegalStateException("Canonical hanging tomato did not spawn at "+above);}setAge(planted,4);}
        finally{planting.remove(key);}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void growth(BlockGrowEvent event){if(crop(event.getBlock())!=null&&!plugin.farmerFertilizing(event.getBlock()))event.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void physics(BlockPhysicsEvent event){var crop=crop(event.getBlock());if(planting.containsKey(position(event.getBlock()))||(crop!=null&&hanging(crop)&&survives(crop)))event.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void dispenserValid(BlockDispenseEvent event){if(event.getItem().getType()!=Material.BONE_MEAL||!(event.getBlock().getBlockData() instanceof org.bukkit.block.data.Directional dispenser))return;var crop=crop(event.getBlock().getRelative(dispenser.getFacing()));if(crop!=null&&!canBoost(crop))event.setCancelled(true);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void dispenser(BlockDispenseEvent event){if(event.getItem().getType()==Material.BONE_MEAL&&event.getBlock().getBlockData() instanceof org.bukkit.block.data.Directional dispenser)boost(event.getBlock().getRelative(dispenser.getFacing()));}
}
