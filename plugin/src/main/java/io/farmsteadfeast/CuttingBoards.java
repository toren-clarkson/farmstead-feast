package io.farmsteadfeast;

import io.papermc.paper.event.block.BlockPreDispenseEvent;
import org.bukkit.*;
import org.bukkit.block.data.Directional;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.enchantments.Enchantment;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.event.*;
import org.bukkit.event.block.BlockDispenseEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.util.Vector;

/** Operate the canonical board through its shared cutting recipes. */
final class CuttingBoards implements Listener {
    private final java.util.Map<java.util.UUID,BoardContainer> containers=new java.util.HashMap<>();
    private FarmsteadFeast plugin;
    void start(FarmsteadFeast plugin){
        this.plugin=plugin;
        for(var world:Bukkit.getWorlds())for(var entity:world.getEntities())if(entity instanceof ItemDisplay board)track(board);
        Bukkit.getScheduler().runTaskTimer(plugin,()->{
            var iterator=containers.values().iterator();while(iterator.hasNext()){var container=iterator.next();if(container.isRemoved()){iterator.remove();continue;}container.sync();}
        },1,1);
    }
    void close(){for(var container:containers.values()){plugin.comparatorSources().remove(container.getLocation().getBlock());container.discard();}containers.clear();}
    private void track(ItemDisplay board){
        if(!board.isValid()||!board.getScoreboardTags().contains("cnk.cutting_board")||containers.containsKey(board.getUniqueId()))return;
        var container=new BoardContainer(board,plugin.comparatorSources());((CraftWorld)board.getWorld()).getHandle().addFreshEntity(container);containers.put(board.getUniqueId(),container);container.sync();
    }
    // Paper is still changing entity sections inside these callbacks; defer native entity mutations.
    @EventHandler public void added(com.destroystokyo.paper.event.entity.EntityAddToWorldEvent event){if(event.getEntity() instanceof ItemDisplay display)Bukkit.getScheduler().runTask(plugin,()->track(display));}
    @EventHandler public void removed(com.destroystokyo.paper.event.entity.EntityRemoveFromWorldEvent event){
        var id=event.getEntity().getUniqueId();var container=containers.get(id);if(container==null)return;
        plugin.comparatorSources().remove(container.getLocation().getBlock());
        Bukkit.getScheduler().runTask(plugin,()->{containers.remove(id,container);if(!container.isRemoved())container.discard();});
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickEntityEvent event){
        var entity=event.getEntity();if(entity.getVehicle()!=null)entity=entity.getVehicle();
        if(!entity.getScoreboardTags().contains("cnk.cutting_board"))return;
        var recipe=Bukkit.getRecipe(NamespacedKey.fromString("cnk:cutting_board"));if(recipe==null)return;
        event.setCancelled(true);Crates.pickItem(event.getPlayer(),recipe.getResult().asOne(),event.getTargetSlot());
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void insert(org.bukkit.event.player.PlayerInteractEntityEvent event){
        if(event.getHand()!=org.bukkit.inventory.EquipmentSlot.HAND||!(event.getRightClicked().getVehicle() instanceof ItemDisplay board)||!board.getScoreboardTags().contains("cnk.cutting_board"))return;
        var container=containers.get(board.getUniqueId());if(container==null)return;var player=event.getPlayer();var held=player.getInventory().getItemInMainHand();if(held.isEmpty())return;
        if(tool(held)==1&&!container.isEmpty()){event.setCancelled(true);return;}
        boolean carve=player.isSneaking()&&(tool(held)!=0||Tag.ITEMS_SWORDS.isTagged(held.getType())||held.getType()==Material.TRIDENT);
        var current=container.getItem(0);var nativeHeld=CraftItemStack.asNMSCopy(held);boolean empty=current.isEmpty();
        if(board.getPassengers().stream().anyMatch(e->e.getScoreboardTags().contains("farmstead_feast.board_carved")))return;
        if((empty&&!carve&&tool(held)!=0)||(!empty&&!net.minecraft.world.item.ItemStack.isSameItemSameComponents(current,nativeHeld)))return;
        int added=empty?1:0;if(added<=0){event.setCancelled(true);return;}
        event.setCancelled(true);var merged=nativeHeld.copyWithCount(current.getCount()+added);container.setItem(0,merged);
        if(player.getGameMode()!=GameMode.CREATIVE)player.getInventory().setItemInMainHand(held.asQuantity(held.getAmount()-added));player.swingMainHand();
        if(carve&&empty){
            var display=board.getPassengers().stream().filter(e->e instanceof ItemDisplay&&e.getScoreboardTags().contains("cnk.cutting_board_item")).map(e->(ItemDisplay)e).findFirst().orElseThrow();display.addScoreboardTag("farmstead_feast.board_carved");
            float angle=Tag.ITEMS_PICKAXES.isTagged(held.getType())||Tag.ITEMS_HOES.isTagged(held.getType())?225:held.getType()==Material.TRIDENT?135:180;
            display.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.FIXED);display.setTransformation(new org.bukkit.util.Transformation(new org.joml.Vector3f(0,-.27f,0),new org.joml.Quaternionf().rotateY((float)Math.PI).rotateZ((float)Math.toRadians(angle)),new org.joml.Vector3f(.6f),new org.joml.Quaternionf()));
        }
        player.getWorld().playSound(board.getLocation(),carve&&empty?Sound.BLOCK_WOOD_PLACE:Sound.BLOCK_WOOD_STEP,SoundCategory.BLOCKS,1,.8f);
    }
    private int tool(ItemStack stack){
        var nativeStack=CraftItemStack.asNMSCopy(stack);
        var data=nativeStack.get(net.minecraft.core.component.DataComponents.CUSTOM_DATA);
        if(data!=null&&data.copyTag().getCompoundOrEmpty("cnk").getBooleanOr("knife",false))return 1;
        if(Tag.ITEMS_AXES.isTagged(stack.getType()))return 2;
        if(Tag.ITEMS_SHOVELS.isTagged(stack.getType()))return 3;
        if(Tag.ITEMS_HOES.isTagged(stack.getType()))return 4;
        if(Tag.ITEMS_PICKAXES.isTagged(stack.getType()))return 5;
        return stack.getType()==Material.NETHER_STAR?7:stack.getType()==Material.SHEARS?6:0;
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void dispense(BlockPreDispenseEvent event){
        var block=event.getBlock();if(block.getType()!=Material.DISPENSER)return;
        var face=((Directional)block.getBlockData()).getFacing();var target=block.getRelative(face);
        var board=target.getWorld().getNearbyEntities(target.getLocation().add(.5,.5,.5),.2,.4,.2).stream().filter(e->e instanceof ItemDisplay&&e.getScoreboardTags().contains("cnk.cutting_board")).findFirst().orElse(null);
        if(board==null)return;
        event.setCancelled(true);
        var protection=new BlockDispenseEvent(block,event.getItemStack().asOne(),new Vector(face.getModX(),face.getModY(),face.getModZ()));Bukkit.getPluginManager().callEvent(protection);if(protection.isCancelled())return;
        var stored=board.getPassengers().stream().filter(e->e instanceof ItemDisplay&&e.getScoreboardTags().contains("cnk.cutting_board_item")).findFirst().orElse(null);
        var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.dummy");if(objective==null)return;
        objective.getScore("$cut_check").setScore(0);int kind=tool(event.getItemStack());
        if(stored!=null&&kind!=0&&!stored.getScoreboardTags().contains("farmstead_feast.board_carved")){
            objective.getScore("$ff_board_automation").setScore(1);
            objective.getScore("$ff_material_tool").setScore(kind);
            objective.getScore("$ff_material_fortune").setScore(event.getItemStack().getEnchantmentLevel(Enchantment.FORTUNE));
            try{QuietCommands.run("execute as "+stored.getUniqueId()+" at @s run function "+(kind==1?"cnk:cutting_board/cut/main":"farmstead_feast:materials/cutting/nonknife"));}
            finally{objective.getScore("$ff_board_automation").setScore(0);}
        }
        boolean success=objective.getScore("$cut_check").getScore()==1;
        if(success){
            var dispenser=(org.bukkit.block.Dispenser)block.getState();var stack=CraftItemStack.asNMSCopy(dispenser.getInventory().getItem(event.getSlot()));
            stack.hurtAndBreak(1,((CraftWorld)block.getWorld()).getHandle(),null,ignored->{});
            dispenser.getInventory().setItem(event.getSlot(),CraftItemStack.asBukkitCopy(stack));
        }
        var level=((CraftWorld)block.getWorld()).getHandle();var pos=new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ());
        level.levelEvent(success?1000:1001,pos,0);level.levelEvent(2000,pos,net.minecraft.core.Direction.valueOf(face.name()).get3DDataValue());
    }
}
