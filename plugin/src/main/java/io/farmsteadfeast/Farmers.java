package io.farmsteadfeast;

import net.minecraft.core.BlockPos;
import net.minecraft.tags.ItemTags;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.ai.Brain;
import net.minecraft.world.entity.ai.behavior.*;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.*;
import org.bukkit.*;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.craftbukkit.entity.CraftVillager;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.world.*;
import java.lang.reflect.*;
import java.util.*;
import java.util.function.Supplier;

/** Extend native farmer work without tagging the shared food carrier as a seed. */
final class Farmers implements Listener {
    private final FarmsteadFeast plugin;
    private final Soils soils;
    private final Field activities,gateEntries,entries,target,boneTarget;
    private final Constructor<?> weighted;
    private final Map<UUID,Binding> bindings=new HashMap<>();
    private final Map<UUID,Frame> active=new HashMap<>();
    private record Crop(ItemDisplay display,String kind){}
    private record Mask(Crop crop,BlockData original,BlockData temporary){}
    private record Seed(int slot,String kind,ItemStack original,ItemStack proxy){}
    private record Plant(Block block,Seed seed){}
    private static final class Frame {final Villager villager;final boolean fertilizing;final Map<Block,Mask> masks=new HashMap<>();final Map<Integer,Seed> seeds=new LinkedHashMap<>();final List<Plant> plants=new ArrayList<>();BlockPos target;int cursor;Frame(Villager villager,boolean fertilizing){this.villager=villager;this.fertilizing=fertilizing;}}
    private record Binding(Villager villager,Brain<?> brain,List<Runnable> restore){}
    Farmers(FarmsteadFeast plugin,Soils soils)throws ReflectiveOperationException{
        this.plugin=plugin;this.soils=soils;activities=field(Brain.class,"availableBehaviorsByPriority");gateEntries=field(GateBehavior.class,"behaviors");entries=field(ShufflingList.class,"entries");target=field(HarvestFarmland.class,"aboveFarmlandPos");boneTarget=field(UseBonemeal.class,"cropPos");
        weighted=ShufflingList.WeightedEntry.class.getDeclaredConstructor(Object.class,int.class);weighted.setAccessible(true);
    }
    private static Field field(Class<?> type,String name)throws ReflectiveOperationException{var value=type.getDeclaredField(name);value.setAccessible(true);return value;}
    private String seed(ItemStack stack){var item=CraftItemStack.asBukkitMirror(stack);if(plugin.isItem(item,"farmstead_feast:cabbage_seeds"))return "cabbage";if(plugin.isItem(item,"farmstead_feast:lantern_fruit_seeds"))return "lantern";if(plugin.isItem(item,"cnk:tomato_seeds"))return "tomato";return plugin.isItem(item,"farmstead_feast:onion")?"onion":null;}
    private Crop crop(org.bukkit.entity.Entity entity){if(!(entity instanceof ItemDisplay display))return null;var tags=display.getScoreboardTags();String kind=tags.contains("farmstead_feast.cabbage_crop")?"cabbage":tags.contains("farmstead_feast.onion_crop")?"onion":tags.contains("cnk.tomato_crop")?"tomato":null;return kind==null?null:new Crop(display,kind);}
    private int age(Crop crop){var score=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.age");return score==null?0:score.getScore(crop.display().getUniqueId().toString()).getScore();}
    void start(){scan();Bukkit.getScheduler().runTaskTimer(plugin,this::scan,1,20);}
    private void scan(){for(var world:Bukkit.getWorlds())for(var villager:world.getEntitiesByClass(org.bukkit.entity.Villager.class))track((CraftVillager)villager);}
    @SuppressWarnings({"rawtypes","unchecked"}) private void track(CraftVillager entity){
        var villager=entity.getHandle();var prior=bindings.get(entity.getUniqueId());if(prior!=null&&prior.brain()==villager.getBrain())return;if(prior!=null)forget(entity.getUniqueId());if(!villager.isAlive())return;
        var binding=new Binding(villager,villager.getBrain(),new ArrayList<>());
        try{
            for(var activityMap:((Map<?,?>)activities.get(villager.getBrain())).values())for(var set:((Map<?,?>)activityMap).values())for(var behavior:List.copyOf((Set<?>)set))replace((BehaviorControl)behavior,binding);
            bindings.put(entity.getUniqueId(),binding);
        }catch(ReflectiveOperationException error){throw new IllegalStateException("Incompatible native farmer work graph",error);}
    }
    @SuppressWarnings({"rawtypes","unchecked"}) private void replace(BehaviorControl<?> behavior,Binding binding)throws ReflectiveOperationException{
        if(!(behavior instanceof GateBehavior<?> gate))return;var list=(List)entries.get(gateEntries.get(gate));
        for(int index=0;index<list.size();index++){var entry=(ShufflingList.WeightedEntry)list.get(index);var original=entry.getData();if(original instanceof HarvestFarmland||original instanceof UseBonemeal){
            var work=(BehaviorControl<Villager>)original;
            if(work.getStatus()==Behavior.Status.RUNNING)work.doStop((ServerLevel)binding.villager().level(),binding.villager(),binding.villager().level().getGameTime());
            BehaviorControl<Villager> replacement=original instanceof HarvestFarmland?new Work():new Fertilize();var value=weighted.newInstance(replacement,entry.getWeight());list.set(index,value);
            binding.restore().add(()->{int at=list.indexOf(value);if(at>=0){if(replacement.getStatus()==Behavior.Status.RUNNING)replacement.doStop((ServerLevel)binding.villager().level(),binding.villager(),binding.villager().level().getGameTime());list.set(at,entry);}});
        }else if(original instanceof BehaviorControl child)replace(child,binding);}
    }
    private void forget(UUID id){var binding=bindings.remove(id);if(binding!=null)for(var restore:binding.restore())restore.run();}
    void close(){for(var id:List.copyOf(bindings.keySet()))forget(id);active.clear();}
    @EventHandler public void loaded(EntitiesLoadEvent event){for(var entity:event.getEntities())if(entity instanceof CraftVillager villager)track(villager);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void spawned(CreatureSpawnEvent event){if(event.getEntity() instanceof CraftVillager villager)Bukkit.getScheduler().runTask(plugin,()->track(villager));}
    @EventHandler public void unloaded(EntitiesUnloadEvent event){for(var entity:event.getEntities())forget(entity.getUniqueId());}
    @EventHandler public void removed(EntityRemoveEvent event){forget(event.getEntity().getUniqueId());}
    private final class Work extends HarvestFarmland {
        @Override protected boolean checkExtraStartConditions(ServerLevel level,Villager villager){return probe(villager,this,false,()->super.checkExtraStartConditions(level,villager));}
        @Override protected void tick(ServerLevel level,Villager villager,long time){probe(villager,this,false,()->{super.tick(level,villager,time);return null;});}
    }
    private final class Fertilize extends UseBonemeal {
        @Override protected boolean checkExtraStartConditions(ServerLevel level,Villager villager){return villager.getInventory().countItem(Items.BONE_MEAL)>0&&probe(villager,this,true,()->super.checkExtraStartConditions(level,villager));}
        @Override protected void tick(ServerLevel level,Villager villager,long time){probe(villager,this,true,()->{super.tick(level,villager,time);return null;});}
    }
    @SuppressWarnings("unchecked") private <T>T probe(Villager villager,Behavior<?> work,boolean fertilizing,Supplier<T> action){
        var frame=new Frame(villager,fertilizing);var inventory=villager.getInventory();
        try{
            frame.target=fertilizing?((Optional<BlockPos>)boneTarget.get(work)).orElse(null):(BlockPos)target.get(work);
            if(!fertilizing)for(int slot=0;slot<inventory.getContainerSize();slot++){var original=inventory.getItem(slot);var kind=seed(original);if(kind==null)continue;var proxy=original.transmuteCopy(Items.WHEAT_SEEDS);frame.seeds.put(slot,new Seed(slot,kind,original.copy(),proxy));inventory.setItem(slot,proxy);}
            var center=villager.blockPosition();for(var entity:villager.getBukkitEntity().getNearbyEntities(2,2,2)){var crop=crop(entity);if(crop==null)continue;var block=entity.getLocation().getBlock();if(Math.abs(block.getX()-center.getX())>1||Math.abs(block.getY()-center.getY())>1||Math.abs(block.getZ()-center.getZ())>1)continue;
                if(block.getType()!=Material.WHEAT&&block.getType()!=Material.PUMPKIN_STEM)continue;var temporary=temporary(crop,fertilizing);frame.masks.put(block,new Mask(crop,block.getBlockData(),temporary));block.setBlockData(temporary,false);}
            active.put(villager.getUUID(),frame);return action.get();
        }catch(ReflectiveOperationException error){throw new IllegalStateException(error);}
        finally{
            active.remove(villager.getUUID());for(var entry:frame.masks.entrySet())if(entry.getValue().crop().display().isValid()&&(entry.getKey().getBlockData().equals(entry.getValue().temporary())||fertilizing&&entry.getKey().getType()==Material.WHEAT))entry.getKey().setBlockData(entry.getValue().original(),false);
            for(var entry:frame.seeds.values()){int count=entry.proxy().getCount();var current=inventory.getItem(entry.slot());if(current==entry.proxy()||current.isEmpty())inventory.setItem(entry.slot(),count==0?ItemStack.EMPTY:entry.original().copyWithCount(count));else if(count>0)refund(villager,entry.original().copyWithCount(count));}
            for(var plant:frame.plants)if(plant.seed().proxy().getCount()==plant.seed().original().getCount()-1&&plant.block().getType()==Material.WHEAT){plant.block().setType(Material.AIR,false);function(villager,plant.block(),plant.seed().kind().equals("lantern")?"farmstead_feast:trails_tales/seeds/place":plant.seed().kind().equals("tomato")?"cnk:seeds/tomato/place":"farmstead_feast:crops/"+plant.seed().kind()+"/place");if(plant.block().getWorld().getNearbyEntities(plant.block().getLocation().add(.5,0,.5),.2,.2,.2).stream().noneMatch(e->crop(e)!=null)){plant.block().setType(Material.AIR,false);refund(villager,plant.seed().original().copyWithCount(1));}}
        }
    }
    private BlockData temporary(Crop crop,boolean fertilizing){int stage=age(crop);return Material.WHEAT.createBlockData(data->((org.bukkit.block.data.Ageable)data).setAge(fertilizing?(stage>=7?7:0):Math.clamp(stage,0,7)));}
    boolean fertilizing(Block block){return active.values().stream().anyMatch(frame->frame.fertilizing&&frame.masks.containsKey(block));}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void fertilize(org.bukkit.event.block.BlockGrowEvent event){
        var block=event.getBlock();var frame=active.values().stream().filter(value->value.fertilizing&&value.masks.containsKey(block)).findFirst().orElse(null);if(frame==null)return;var mask=frame.masks.get(block);if(!block.getBlockData().equals(mask.temporary()))return;
        event.setCancelled(true);frame.masks.remove(block);block.setBlockData(mask.original(),false);boolean allowed=true;
        if(mask.original().getMaterial()!=Material.WHEAT){var candidate=block.getState();var data=mask.original().clone();if(data instanceof org.bukkit.block.data.Ageable age&&event.getNewState().getBlockData() instanceof org.bukkit.block.data.Ageable grown)age.setAge(Math.min(age.getMaximumAge(),grown.getAge()));candidate.setBlockData(data);var actual=new org.bukkit.event.block.BlockGrowEvent(block,candidate);Bukkit.getPluginManager().callEvent(actual);allowed=!actual.isCancelled();}
        if(allowed){var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.dummy");objective.getScore("$ff_villager_fertilize").setScore(1);try{soils.grow(block);}finally{objective.getScore("$ff_villager_fertilize").setScore(0);}}
        if(mask.crop().display().isValid()&&(block.getType()==Material.WHEAT||block.getType()==Material.PUMPKIN_STEM)){var temporary=temporary(mask.crop(),true);frame.masks.put(block,new Mask(mask.crop(),block.getBlockData(),temporary));block.setBlockData(temporary,false);}
    }
    private void function(Villager actor,Block block,String function){var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.dummy");objective.getScore("$ff_villager_plant").setScore(1);try{QuietCommands.run("execute as "+actor.getUUID()+" in "+block.getWorld().getKey()+" positioned "+block.getX()+" "+block.getY()+" "+block.getZ()+" run function "+function);}finally{objective.getScore("$ff_villager_plant").setScore(0);}}
    private void refund(Villager actor,ItemStack stack){var rest=actor.getInventory().addItem(stack);if(!rest.isEmpty())actor.getBukkitEntity().getWorld().dropItemNaturally(actor.getBukkitEntity().getLocation(),CraftItemStack.asBukkitCopy(rest));}
    @EventHandler(priority=EventPriority.MONITOR) public void change(EntityChangeBlockEvent event){
        var frame=active.get(event.getEntity().getUniqueId());if(frame==null)return;var mask=frame.masks.get(event.getBlock());
        if(mask!=null&&event.getTo().isAir()){
            if(event.isCancelled()||!event.getBlock().getBlockData().equals(mask.temporary()))return;event.setCancelled(true);frame.masks.remove(event.getBlock());event.getBlock().setBlockData(mask.original(),false);
            var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.dummy");objective.getScore("$ff_villager_harvest").setScore(1);
            try{var crop=mask.crop();QuietCommands.run("execute as "+crop.display().getUniqueId()+" at @s run function "+(crop.kind().equals("tomato")?"cnk:crops/tomato/break":"farmstead_feast:crops/"+crop.kind()+"/break"));}
            finally{objective.getScore("$ff_villager_harvest").setScore(0);}return;
        }
        if(frame.target==null||!frame.target.equals(new BlockPos(event.getBlock().getX(),event.getBlock().getY(),event.getBlock().getZ())))return;
        for(int slot=frame.cursor;slot<frame.villager.getInventory().getContainerSize();slot++){var stack=frame.villager.getInventory().getItem(slot);if(stack.isEmpty()||!stack.is(ItemTags.VILLAGER_PLANTABLE_SEEDS)||!(stack.getItem() instanceof BlockItem item))continue;
            if(org.bukkit.craftbukkit.block.data.CraftBlockData.createData(item.getBlock().defaultBlockState()).getMaterial()!=event.getTo())return;frame.cursor=slot+1;var seed=frame.seeds.get(slot);
            if(!event.isCancelled()&&seed!=null){
                var at=new BlockPos(event.getBlock().getX(),event.getBlock().getY(),event.getBlock().getZ());
                if(!seed.kind().equals("tomato")&&!seed.kind().equals("lantern")&&!org.bukkit.craftbukkit.event.CraftEventFactory.callEntityChangeBlockEvent(frame.villager,at,net.minecraft.world.level.block.Blocks.PUMPKIN_STEM.defaultBlockState()))event.setCancelled(true);
                else frame.plants.add(new Plant(event.getBlock(),seed));
            }return;
        }
    }
}
