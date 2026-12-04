package io.farmsteadfeast;

import io.netty.channel.*;
import net.minecraft.network.protocol.game.ClientboundRecipeBookAddPacket;
import net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket;
import net.minecraft.world.entity.player.StackedItemContents;
import net.minecraft.world.item.crafting.*;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.display.*;
import net.minecraft.resources.*;
import net.minecraft.core.registries.Registries;
import org.bukkit.*;
import org.bukkit.craftbukkit.CraftServer;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.Player;
import org.bukkit.event.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import java.util.*;

/** Vanilla clients count carrier IDs; send craftability from actual native predicates. */
final class RecipeBookVisuals implements Listener {
    private static final String HANDLER="farmstead_feast_recipe_book";
    private final FarmsteadFeast plugin;
    private final Map<UUID,View> views=new HashMap<>();
    private Map<RecipeDisplayId,Tracked> recipes=Map.of();
    private record Tracked(ResourceKey<Recipe<?>> key,Recipe<?> recipe,RecipeDisplayEntry display) {}
    private static final class View extends ChannelOutboundHandlerAdapter {
        volatile Map<RecipeDisplayId,Boolean> craftable=Map.of();
        ItemStack[] inventory;
        final Set<Identifier> internalAdvancements=new HashSet<>();
        @Override public void write(ChannelHandlerContext ctx,Object packet,ChannelPromise promise)throws Exception{
            if(packet instanceof net.minecraft.network.protocol.game.ClientboundSystemChatPacket chat&&!chat.overlay()&&quietFeedback(chat.content())){promise.trySuccess();return;}
            if(packet instanceof ClientboundUpdateAdvancementsPacket advancements){packet=quietAdvancements(advancements,internalAdvancements);if(packet==null){promise.trySuccess();return;}}
            super.write(ctx,packet instanceof ClientboundRecipeBookAddPacket book?rewrite(book,craftable):packet,promise);
        }
    }
    static boolean quietFeedback(net.minecraft.network.chat.Component message){
        if(!(message.getContents() instanceof net.minecraft.network.chat.contents.TranslatableContents translated))return false;
        String key=translated.getKey();
        if(key.equals("chat.type.admin")){for(var arg:translated.getArgs())if(arg instanceof net.minecraft.network.chat.Component child&&quietFeedback(child))return true;return false;}
        boolean success=key.equals("commands.trigger.set.success")||key.equals("commands.trigger.add.success")||key.equals("commands.trigger.simple.success")||key.equals("commands.function.success.single")||key.equals("commands.function.success.multiple")||key.equals("commands.function.result");
        if(!success)return false;String detail=java.util.Arrays.stream(translated.getArgs()).map(arg->arg instanceof net.minecraft.network.chat.Component c?c.getString():String.valueOf(arg)).collect(java.util.stream.Collectors.joining(" "));return detail.contains("cnk:")||detail.contains("cnk.")||detail.contains("farmstead_feast:")||detail.contains("dcf:");
    }
    private static final Set<Identifier> COOLDOWN=Set.of("cooldown","seed","gift_box","parcel","pail","wine/get_time","scythe","sweet_berry_scythe","sprite_use").stream().map(id->Identifier.parse("cnk:"+id)).collect(java.util.stream.Collectors.toUnmodifiableSet());
    static ClientboundUpdateAdvancementsPacket quietAdvancements(ClientboundUpdateAdvancementsPacket packet,Set<Identifier> cached){
        if(packet.shouldReset())cached.clear();
        if(packet.added().isEmpty()&&packet.removed().isEmpty()&&packet.progress().isEmpty())return packet;
        var added=packet.added().stream().filter(row->!COOLDOWN.contains(row.advancement().id())||cached.add(row.advancement().id())).toList();
        var removed=new HashSet<>(packet.removed());removed.removeAll(COOLDOWN);var progress=new HashMap<>(packet.progress());progress.keySet().removeAll(COOLDOWN);
        if(!packet.shouldReset()&&added.isEmpty()&&removed.isEmpty()&&progress.isEmpty())return null;
        return new ClientboundUpdateAdvancementsPacket(packet.shouldReset(),added,removed,progress,packet.showAdvancements());
    }
    RecipeBookVisuals(FarmsteadFeast plugin){this.plugin=plugin;}
    void start(){for(var player:Bukkit.getOnlinePlayers())install(player);Bukkit.getScheduler().runTaskTimer(plugin,()->{for(var player:Bukkit.getOnlinePlayers())update(player,false);},1,5);}
    void rebuild(Set<NamespacedKey> keys){
        var manager=((CraftServer)Bukkit.getServer()).getServer().getRecipeManager();var next=new LinkedHashMap<RecipeDisplayId,Tracked>();
        for(var id:keys){var key=ResourceKey.<Recipe<?>>create(Registries.RECIPE,Identifier.parse(id.toString()));var holder=manager.byKey(key).orElseThrow();manager.listDisplaysForRecipe(key,display->next.put(display.id(),new Tracked(key,holder.value(),display)));}
        recipes=Map.copyOf(next);for(var player:Bukkit.getOnlinePlayers())update(player,true);
    }
    private void install(Player player){
        var view=new View();views.put(player.getUniqueId(),view);var channel=((CraftPlayer)player).getHandle().connection.connection.channel;
        channel.eventLoop().execute(()->{if(channel.pipeline().get(HANDLER)!=null)channel.pipeline().remove(HANDLER);channel.pipeline().addBefore("packet_handler",HANDLER,view);});
        update(player,true);
    }
    static ClientboundRecipeBookAddPacket rewrite(ClientboundRecipeBookAddPacket packet,Map<RecipeDisplayId,Boolean> craftable){
        return new ClientboundRecipeBookAddPacket(packet.entries().stream().map(entry->{
            var allowed=craftable.get(entry.contents().id());if(allowed==null)return entry;var original=entry.contents();
            var display=new RecipeDisplayEntry(original.id(),original.display(),original.group(),original.category(),allowed?Optional.of(List.of()):Optional.empty());
            return new ClientboundRecipeBookAddPacket.Entry(display,entry.flags());
        }).toList(),packet.replace());
    }
    static boolean canCraft(Recipe<?> recipe,ItemStack[] inventory){
        return canCraftNative(recipe,Arrays.stream(inventory).map(stack->stack==null?net.minecraft.world.item.ItemStack.EMPTY:CraftItemStack.asNMSCopy(stack)).toArray(net.minecraft.world.item.ItemStack[]::new));
    }
    private static boolean canCraftNative(Recipe<?> recipe,net.minecraft.world.item.ItemStack[] inventory){
        var contents=new StackedItemContents();contents.initializeExtras(recipe,null);
        for(var stack:inventory)if(!stack.isEmpty())contents.accountSimpleStack(stack);
        return contents.canCraft(recipe,null);
    }
    private void update(Player player,boolean force){
        var view=views.get(player.getUniqueId());if(view==null)return;
        var available=new ArrayList<ItemStack>(Arrays.asList(player.getInventory().getStorageContents()));
        var top=player.getOpenInventory().getTopInventory();
        if(top instanceof CraftingInventory grid)available.addAll(Arrays.asList(grid.getMatrix()));
        else if(top instanceof FurnaceInventory furnace)available.add(furnace.getSmelting());
        var inventory=available.stream().map(stack->stack==null?null:stack.clone()).toArray(ItemStack[]::new);
        if(!force&&Arrays.equals(view.inventory,inventory))return;view.inventory=inventory;
        var nativePlayer=((CraftPlayer)player).getHandle();var next=new HashMap<RecipeDisplayId,Boolean>();var updates=new ArrayList<ClientboundRecipeBookAddPacket.Entry>();
        var nativeInventory=Arrays.stream(inventory).map(stack->stack==null?net.minecraft.world.item.ItemStack.EMPTY:CraftItemStack.asNMSCopy(stack)).toArray(net.minecraft.world.item.ItemStack[]::new);
        for(var entry:recipes.entrySet()){
            var tracked=entry.getValue();boolean allowed=canCraftNative(tracked.recipe(),nativeInventory);next.put(entry.getKey(),allowed);
            if((force||!Objects.equals(view.craftable.get(entry.getKey()),allowed))&&nativePlayer.getRecipeBook().contains(tracked.key()))updates.add(new ClientboundRecipeBookAddPacket.Entry(tracked.display(),false,false));
        }
        view.craftable=Map.copyOf(next);
        if(!updates.isEmpty())nativePlayer.connection.send(rewrite(new ClientboundRecipeBookAddPacket(updates,false),view.craftable));
    }
    @EventHandler public void joined(PlayerJoinEvent e){install(e.getPlayer());}
    @EventHandler public void quit(PlayerQuitEvent e){views.remove(e.getPlayer().getUniqueId());}
    void close(){for(var player:Bukkit.getOnlinePlayers()){
        var channel=((CraftPlayer)player).getHandle().connection.connection.channel;channel.eventLoop().execute(()->{if(channel.pipeline().get(HANDLER)!=null)channel.pipeline().remove(HANDLER);});
    }views.clear();}
}
