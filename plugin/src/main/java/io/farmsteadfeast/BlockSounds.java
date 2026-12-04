package io.farmsteadfeast;

import net.minecraft.world.level.block.SoundType;
import org.bukkit.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;

/** Replace the native item/carrier's placement sound with the source material. */
final class BlockSounds implements Listener {
    private final FarmsteadFeast plugin;
    BlockSounds(FarmsteadFeast plugin){this.plugin=plugin;}
    static SoundType sound(String id){
        if(!id.startsWith("farmstead_feast:"))return null;String name=id.substring("farmstead_feast:".length());
        if(name.equals("camp_oven"))return SoundType.LANTERN;
        if(name.equals("bamboo_basket")||name.equals("bamboo_cabinet"))return SoundType.BAMBOO_WOOD;
        if(name.equals("cherry_cabinet"))return SoundType.CHERRY_WOOD;
        if(name.equals("crimson_cabinet")||name.equals("warped_cabinet"))return SoundType.NETHER_WOOD;
        if(name.equals("wooden_basket")||name.endsWith("_cabinet")||name.endsWith("_crate")||name.endsWith("canvas_sign")||name.equals("rope_fence")||name.equals("rope_fence_gate"))return SoundType.WOOD;
        if(name.equals("tatami")||name.endsWith("tatami_mat")||name.equals("rice_bag")||name.equals("rope")||name.equals("safety_net"))return SoundType.WOOL;
        if(name.equals("canvas_rug")||name.equals("straw_bale")||name.equals("rice_bale")||name.endsWith("mushroom_colony")||name.startsWith("wild_")||name.equals("sandy_shrub"))return SoundType.GRASS;
        if(name.equals("organic_compost"))return SoundType.CROP;
        if(name.equals("rich_soil")||name.equals("rich_soil_farmland"))return SoundType.GRAVEL;
        return null;
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void placed(BlockPlaceEvent event){
        if(!event.canBuild()||event instanceof BlockMultiPlaceEvent)return;var expected=sound(plugin.identity(event.getItemInHand()));if(expected==null)return;
        // Ropes already perform their source placement and sound in one protected interaction.
        if(Ropes.NAMES.contains(plugin.identity(event.getItemInHand()).substring("farmstead_feast:".length())))return;
        var item=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(event.getItemInHand());if(!(item.getItem() instanceof net.minecraft.world.item.BlockItem blockItem))return;
        var original=blockItem.getBlock().defaultBlockState().getSoundType();if(original.getPlaceSound().equals(expected.getPlaceSound()))return;
        var location=event.getBlockPlaced().getLocation();var wrong=net.minecraft.core.registries.BuiltInRegistries.SOUND_EVENT.getKey(original.getPlaceSound()).toString();var correct=net.minecraft.core.registries.BuiltInRegistries.SOUND_EVENT.getKey(expected.getPlaceSound()).toString();
        Bukkit.getScheduler().runTask(plugin,()->{if(event.isCancelled()||!event.canBuild())return;for(var player:location.getWorld().getPlayers())if(player.getLocation().distanceSquared(location)<256)player.stopSound(wrong,SoundCategory.BLOCKS);location.getWorld().playSound(location,correct,SoundCategory.BLOCKS,(expected.getVolume()+1)/2,expected.getPitch()*.8f);});
    }
}
