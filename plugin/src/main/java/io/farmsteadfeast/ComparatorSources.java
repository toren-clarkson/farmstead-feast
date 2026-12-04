package io.farmsteadfeast;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.SignalGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.ComparatorBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.ComparatorMode;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.block.Block;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.event.*;
import org.bukkit.event.block.BlockRedstoneEvent;
import org.bukkit.inventory.ItemStack;
import java.lang.reflect.Method;
import java.util.*;

/** Native comparators reading inventories/stages stored by display-based blocks. */
final class ComparatorSources implements Listener {
    private final Map<Block,Integer> sources=new HashMap<>();
    private final Map<Block,Pending> targets=new HashMap<>();
    private final Set<Block> removed=new HashSet<>();
    private final Method alternate,input,frame,neighbors;
    private boolean applying;
    private static final class Pending {int output,desired,due=-1;Pending(int output){this.output=output;desired=output;}}
    ComparatorSources()throws ReflectiveOperationException{
        alternate=DiodeBlock.class.getDeclaredMethod("getAlternateSignal",SignalGetter.class,BlockPos.class,BlockState.class);
        input=ComparatorBlock.class.getDeclaredMethod("getInputSignal",Level.class,BlockPos.class,BlockState.class);
        frame=ComparatorBlock.class.getDeclaredMethod("getItemFrame",Level.class,Direction.class,BlockPos.class);
        neighbors=DiodeBlock.class.getDeclaredMethod("updateNeighborsInFront",Level.class,BlockPos.class,BlockState.class);
        for(var method:List.of(alternate,input,frame,neighbors))method.setAccessible(true);
    }
    void start(FarmsteadFeast plugin){Bukkit.getScheduler().runTaskTimer(plugin,this::tick,1,1);}
    private static BlockPos pos(Block block){return new BlockPos(block.getX(),block.getY(),block.getZ());}
    private static boolean loaded(Block block){return block.getWorld().isChunkLoaded(block.getX()>>4,block.getZ()>>4);}
    static int fullness(ItemStack[] items){float fullness=0;boolean any=false;for(var item:items)if(item!=null&&!item.isEmpty()){fullness+=(float)item.getAmount()/Math.min(64,item.getMaxStackSize());any=true;}return Math.clamp((int)Math.floor(fullness/items.length*14)+(any?1:0),0,15);}
    void put(Block block,int signal){var old=sources.put(block,Math.clamp(signal,0,15));if(old==null||old!=signal)scan(block);}
    void remove(Block block){if(sources.remove(block)!=null)removed.add(block);}
    private int virtual(Block block,BlockState state)throws ReflectiveOperationException{
        var level=((CraftWorld)block.getWorld()).getHandle();var at=pos(block);var direction=state.getValue(ComparatorBlock.FACING);var first=at.relative(direction);var b=block.getWorld().getBlockAt(first.getX(),first.getY(),first.getZ());
        if(!loaded(b))return -1;var direct=sources.get(b);if(direct!=null)return direct;
        var backing=level.getBlockState(first);if(backing.hasAnalogOutputSignal()||!backing.isRedstoneConductor(level,first)||(int)input.invoke(Blocks.COMPARATOR,level,at,state)>=15)return -1;
        var second=first.relative(direction);b=block.getWorld().getBlockAt(second.getX(),second.getY(),second.getZ());if(!loaded(b)||!sources.containsKey(b))return -1;
        var itemFrame=(net.minecraft.world.entity.decoration.ItemFrame)frame.invoke(Blocks.COMPARATOR,level,direction,second);return Math.max(sources.get(b),itemFrame==null?0:itemFrame.getAnalogOutput());
    }
    private void scan(Block source){for(var direction:Direction.Plane.HORIZONTAL)for(int distance=1;distance<=2;distance++){var at=pos(source).relative(direction,distance);var block=source.getWorld().getBlockAt(at.getX(),at.getY(),at.getZ());if(loaded(block)&&block.getType()==Material.COMPARATOR)watch(block);}}
    private void watch(Block block){
        try{
            var level=((CraftWorld)block.getWorld()).getHandle();var at=pos(block);var state=level.getBlockState(at);if(!(state.getBlock() instanceof ComparatorBlock)){targets.remove(block);return;}
            int signal=virtual(block,state);if(signal<0){if(targets.remove(block)!=null)level.scheduleTick(at,Blocks.COMPARATOR,2);return;}var be=(ComparatorBlockEntity)level.getBlockEntity(at);if(be==null)return;
            int side=(int)alternate.invoke(Blocks.COMPARATOR,level,at,state);int desired=side>signal?0:state.getValue(ComparatorBlock.MODE)==ComparatorMode.SUBTRACT?signal-side:signal;
            var target=targets.computeIfAbsent(block,ignored->new Pending(be.getOutputSignal()));
            if(desired!=target.desired){target.desired=desired;target.due=Bukkit.getCurrentTick()+2;}
            else if(target.due<0&&(be.getOutputSignal()!=desired||state.getValue(ComparatorBlock.POWERED)!=(desired>0)))target.due=Bukkit.getCurrentTick()+2;
            if(target.due>=0&&Bukkit.getCurrentTick()>=target.due){apply(block,target);target.due=-1;}
        }catch(ReflectiveOperationException error){throw new IllegalStateException("Incompatible native comparator bridge",error);}
    }
    private void apply(Block block,Pending target)throws ReflectiveOperationException{
        var level=((CraftWorld)block.getWorld()).getHandle();var at=pos(block);var state=level.getBlockState(at);boolean powered=state.getValue(ComparatorBlock.POWERED);boolean next=target.desired>0;
        if(powered!=next){var event=new BlockRedstoneEvent(block,powered?15:0,next?15:0);applying=true;try{Bukkit.getPluginManager().callEvent(event);}finally{applying=false;}if((event.getNewCurrent()>0)!=next)return;}
        if(!level.getBlockState(at).equals(state))return;var be=(ComparatorBlockEntity)level.getBlockEntity(at);if(be==null)return;be.setOutputSignal(target.desired);be.setChanged();target.output=target.desired;
        state=state.setValue(ComparatorBlock.POWERED,next);level.setBlock(at,state,2);neighbors.invoke(Blocks.COMPARATOR,level,at,state);
    }
    private void tick(){
        // Entity/chunk removal callbacks cannot safely update neighbor tickets.
        var notifications=List.copyOf(removed);removed.clear();for(var block:notifications)if(loaded(block))scan(block);
        for(var block:List.copyOf(sources.keySet()))if(loaded(block))scan(block);for(var block:List.copyOf(targets.keySet()))if(!loaded(block))targets.remove(block);else watch(block);
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void nativeSignal(BlockRedstoneEvent event){
        if(applying)return;var target=targets.get(event.getBlock());if(target==null||!loaded(event.getBlock()))return;
        try{var level=((CraftWorld)event.getBlock().getWorld()).getHandle();var at=pos(event.getBlock());var state=level.getBlockState(at);if(!(state.getBlock() instanceof ComparatorBlock)||virtual(event.getBlock(),state)<0)return;
            // Native carrier reads must not erase the virtual block's last applied signal.
            if(level.getBlockEntity(at) instanceof ComparatorBlockEntity be)be.setOutputSignal(target.output);event.setNewCurrent(event.getOldCurrent());
        }catch(ReflectiveOperationException error){throw new IllegalStateException(error);}
    }
    void close(){for(var block:targets.keySet())if(loaded(block)){var level=((CraftWorld)block.getWorld()).getHandle();level.scheduleTick(pos(block),Blocks.COMPARATOR,2);}sources.clear();targets.clear();removed.clear();}
}
