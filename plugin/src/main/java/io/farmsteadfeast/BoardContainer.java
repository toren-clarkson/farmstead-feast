package io.farmsteadfeast;

import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.item.ItemStack;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.ItemDisplay;
import java.util.*;

/** Transient native hopper endpoint; the canonical display remains the saved inventory. */
final class BoardContainer extends ContainerEndpoint {
    static final String STACKED="farmstead_feast.board_stack";
    private final ItemDisplay board;
    private final ComparatorSources comparators;
    private ItemStack snapshot=ItemStack.EMPTY;
    private final SimpleContainer inventory=new SimpleContainer(1){
        @Override public org.bukkit.Location getLocation(){return board.getLocation();}
        @Override public void setChanged(){super.setChanged();commit();}
    };
    private boolean syncing;
    private boolean initialized;
    BoardContainer(ItemDisplay board,ComparatorSources comparators){
        super(board.getLocation());this.board=board;this.comparators=comparators;inventory.setMaxStackSize(1);
    }
    private ItemDisplay stored(){
        for(var passenger:((org.bukkit.craftbukkit.entity.CraftEntity)board).getHandle().getPassengers())
            if(passenger instanceof net.minecraft.world.entity.Display.ItemDisplay&&passenger.entityTags().contains("cnk.cutting_board_item"))return (ItemDisplay)passenger.getBukkitEntity();
        return null;
    }
    private void appearance(ItemDisplay display){
        if(display.getScoreboardTags().contains("farmstead_feast.board_carved")||display.getScoreboardTags().contains("farmstead_feast.board_visual_v2"))return;
        var transform=display.getTransformation();transform.getLeftRotation().normalize();transform.getRightRotation().normalize();display.setTransformation(transform);
        display.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.FIXED);display.addScoreboardTag("farmstead_feast.board_visual_v2");
    }
    @Override protected void sync(){
        if(!board.isValid()||isRemoved()){syncing=true;try{inventory.clearContent();snapshot=ItemStack.EMPTY;}finally{syncing=false;}return;}
        var display=stored();var current=display==null?ItemStack.EMPTY:((net.minecraft.world.entity.Display.ItemDisplay)((org.bukkit.craftbukkit.entity.CraftEntity)display).getHandle()).getItemStack();
        if(display!=null)appearance(display);
        if(initialized&&ItemStack.matches(current,snapshot))return;
        current=current.copy();initialized=true;
        if(display!=null&&!display.getScoreboardTags().contains(STACKED)){
            // Legacy CNK copied the held stack visually but consumed only one physical item.
            current.setCount(1);display.setItemStack(CraftItemStack.asBukkitCopy(current));display.addScoreboardTag(STACKED);
        }
        if(current.getCount()>1){board.getWorld().dropItemNaturally(board.getLocation(),CraftItemStack.asBukkitCopy(current.copyWithCount(current.getCount()-1)));current.setCount(1);display.setItemStack(CraftItemStack.asBukkitCopy(current));}
        if(!ItemStack.matches(current,snapshot)){
            syncing=true;try{inventory.setItem(0,current.copy());snapshot=current.copy();}finally{syncing=false;}
        }
        comparators.put(board.getLocation().getBlock(),ComparatorSources.fullness(new org.bukkit.inventory.ItemStack[]{CraftItemStack.asBukkitCopy(current)}));
    }
    private void commit(){
        if(syncing||!board.isValid())return;var current=inventory.getItem(0);var display=stored();
        if(current.isEmpty()){if(display!=null)display.remove();}
        else{
            if(display==null){display=board.getWorld().spawn(board.getLocation(),ItemDisplay.class);display.addScoreboardTag("cnk.cutting_board_item");display.setTransformation(new org.bukkit.util.Transformation(new org.joml.Vector3f(0,-.42f,-.05f),new org.joml.Quaternionf(0,.5f,0,1),new org.joml.Vector3f(.55f),new org.joml.Quaternionf(-1,0,0,1)));display.setRotation(board.getYaw(),board.getPitch());board.addPassenger(display);}
            display.addScoreboardTag(STACKED);display.setItemStack(CraftItemStack.asBukkitCopy(current));
            appearance(display);
        }
        snapshot=current.copy();
        comparators.put(board.getLocation().getBlock(),ComparatorSources.fullness(new org.bukkit.inventory.ItemStack[]{CraftItemStack.asBukkitCopy(current)}));
    }
    @Override protected Container contents(){return inventory;}
    @Override public boolean stillValid(net.minecraft.world.entity.player.Player player){return board.isValid();}
    @Override public boolean canPlaceItem(int slot,ItemStack stack){return board.isValid();}
    @Override public boolean canTakeItem(Container destination,int slot,ItemStack stack){return board.isValid();}
}
