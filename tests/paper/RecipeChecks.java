package io.farmsteadfeast.tests;

import com.google.gson.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.entity.Item;
import org.bukkit.inventory.*;
import org.bukkit.enchantments.Enchantment;
import org.bukkit.plugin.java.JavaPlugin;

/** Isolated real-Paper checks; never installed on the user's server. */
public final class RecipeChecks extends JavaPlugin implements org.bukkit.event.Listener {
    int checks;
    final Map<String,ItemStack> items=new LinkedHashMap<>();
    final List<JsonObject> thermal=new ArrayList<>();
    final Set<String> validatedRecipes=new TreeSet<>();
    boolean failed;
    boolean generationDone;
    boolean comparatorDelayDone,denyVirtualPower;
    boolean denyFarmerChange,denyFarmerPickup,denyFarmerGrowth;
    @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.HIGHEST) public void farmerGrowth(org.bukkit.event.block.BlockGrowEvent event){if(denyFarmerGrowth)event.setCancelled(true);}
    @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.HIGHEST) public void farmerProtection(org.bukkit.event.entity.EntityChangeBlockEvent event){if(denyFarmerChange&&event.getEntity() instanceof org.bukkit.entity.Villager)event.setCancelled(true);}
    @org.bukkit.event.EventHandler public void farmerPickup(org.bukkit.event.entity.EntityPickupItemEvent event){if(denyFarmerPickup&&event.getEntity() instanceof org.bukkit.entity.Villager)event.setCancelled(true);}
    @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.HIGHEST) public void redstone(org.bukkit.event.block.BlockRedstoneEvent event){if(denyVirtualPower)event.setNewCurrent(event.getOldCurrent());}
    boolean denyPlacement;
    boolean denyInteraction,denyBreaking;
    boolean denyPiston;
    boolean denyMatHead;
    boolean denyBasketPickup;
    boolean denyDispense,denyTomatoDamage;
    boolean denyBoardTransfer;
    @org.bukkit.event.EventHandler public void transfer(org.bukkit.event.inventory.InventoryMoveItemEvent event){if(denyBoardTransfer)event.setCancelled(true);}
    boolean denyTaming;
    int tamingEvents;
    java.lang.reflect.Method bookCraftability;
    @org.bukkit.event.EventHandler public void pickup(org.bukkit.event.inventory.InventoryPickupItemEvent event){if(denyBasketPickup)event.setCancelled(true);}
    @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.HIGHEST) public void protect(org.bukkit.event.block.BlockDispenseEvent event){if(denyDispense)event.setCancelled(true);}
    @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.HIGHEST) public void protect(org.bukkit.event.entity.EntityDamageByEntityEvent event){if(denyTomatoDamage&&event.getDamager() instanceof org.bukkit.entity.Snowball)event.setCancelled(true);}
    void check(boolean condition,String label){checks++;if(!condition)throw new AssertionError(label);}
    void guarded(Runnable action){if(failed)return;try{action.run();}catch(Throwable error){failed=true;getLogger().log(java.util.logging.Level.SEVERE,"FF_PAPER_FAIL",error);finish();}}
    @Override public void onEnable(){Bukkit.getPluginManager().registerEvents(this,this);Bukkit.getScheduler().runTaskLater(this,()->guarded(this::start),5);}
    @org.bukkit.event.EventHandler public void protect(org.bukkit.event.block.BlockPlaceEvent event){if(denyPlacement||(denyMatHead&&event instanceof org.bukkit.event.block.BlockMultiPlaceEvent))event.setCancelled(true);}
    @org.bukkit.event.EventHandler public void protect(org.bukkit.event.player.PlayerInteractEvent event){if(denyInteraction)event.setUseInteractedBlock(org.bukkit.event.Event.Result.DENY);}
    @org.bukkit.event.EventHandler public void protect(org.bukkit.event.block.BlockBreakEvent event){if(denyBreaking)event.setCancelled(true);}
    @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.HIGHEST) public void protect(org.bukkit.event.block.BlockPistonExtendEvent event){if(denyPiston)event.setCancelled(true);}
    @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.HIGHEST) public void protect(org.bukkit.event.block.BlockPistonRetractEvent event){if(denyPiston)event.setCancelled(true);}
    @org.bukkit.event.EventHandler public void protect(org.bukkit.event.player.PlayerInteractEntityEvent event){if(denyInteraction)event.setCancelled(true);}
    @org.bukkit.event.EventHandler public void tame(org.bukkit.event.entity.EntityTameEvent event){tamingEvents++;if(denyTaming)event.setCancelled(true);}
    ItemStack stack(JsonObject d){
        try{
            var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");
            var method=plugin.getClass().getDeclaredMethod("makeStack",JsonObject.class);method.setAccessible(true);
            return (ItemStack)method.invoke(plugin,d);
        }catch(ReflectiveOperationException error){throw new IllegalStateException(error);}
    }
    ItemStack[] matrix(JsonObject row,int variedGroup,String varied){
        ItemStack[] matrix=new ItemStack[9];
        if(row.has("pattern")){
            int y=0;List<String> keys=new ArrayList<>(row.getAsJsonObject("keys").keySet());
            for(var line:row.getAsJsonArray("pattern")){
                String value=line.getAsString();for(int x=0;x<value.length();x++){
                    String k=""+value.charAt(x);if(k.equals(" "))continue;
                    String id=keys.indexOf(k)==variedGroup?varied:row.getAsJsonObject("keys").getAsJsonArray(k).get(0).getAsString();
                    matrix[y*3+x]=items.get(id).clone();
                }y++;
            }
        }else{
            int slot=0;for(var group:row.getAsJsonArray("ingredient_groups")){
                String id=slot==variedGroup?varied:group.getAsJsonArray().get(0).getAsString();matrix[slot++]=items.get(id).clone();
            }
        }
        return matrix;
    }
    void craft(JsonObject row,ItemStack[] matrix){
        var world=Bukkit.getWorlds().getFirst();
        var recipe=Bukkit.getCraftingRecipe(matrix,world);
        check(recipe instanceof org.bukkit.Keyed && ((org.bukkit.Keyed)recipe).getKey().toString().equals(row.get("recipe").getAsString()),"Native matrix chooses "+row.get("source_recipe"));
        var result=Bukkit.craftItemResult(matrix,world);
        var expected=row.has("stack")?stack(row.getAsJsonObject("stack")):items.get(row.get("canonical_output").getAsString());
        check(result.getResult().isSimilar(expected),"Canonical output "+row.get("source_recipe"));
        check(result.getResult().getAmount()==row.get("quantity").getAsInt(),"Source yield "+row.get("source_recipe"));
        try{
            var manager=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer().getRecipeManager();
            var key=net.minecraft.resources.ResourceKey.<net.minecraft.world.item.crafting.Recipe<?>>create(net.minecraft.core.registries.Registries.RECIPE,net.minecraft.resources.Identifier.parse(row.get("recipe").getAsString()));
            check((boolean)bookCraftability.invoke(null,manager.byKey(key).orElseThrow().value(),matrix),"Recipe book recognizes actual valid ingredients including renamed stacks "+row.get("source_recipe"));
        }catch(ReflectiveOperationException error){throw new IllegalStateException(error);}
        // Validate native remaining items, including custom milk bottles/bowls.
        var positioned=net.minecraft.world.item.crafting.CraftingInput.ofPositioned(3,3,Arrays.stream(matrix).map(s->s==null?net.minecraft.world.item.ItemStack.EMPTY:org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(s)).toList());var nativeInput=positioned.input();
        var original=net.minecraft.world.item.crafting.CraftingRecipe.defaultCraftingReminder(nativeInput);
        var actual=result.getResultingMatrix();
        for(int slot=0;slot<matrix.length;slot++){
            if(matrix[slot]==null)continue;
            var remainder=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(matrix[slot]).get(net.minecraft.core.component.DataComponents.USE_REMAINDER);
            int trimmed=(slot/3-positioned.top())*nativeInput.width()+slot%3-positioned.left();
            if(remainder!=null&&original.get(trimmed).isEmpty()){
                var expectedRemainder=org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(remainder.convertInto().create());
                check(actual[slot]!=null&&actual[slot].isSimilar(expectedRemainder),"Custom ingredient container returned "+row.get("source_recipe"));
            }
        }
    }
    void start(){
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");check(plugin!=null&&plugin.isEnabled(),"Companion enabled");
        bookChecks();
        JsonObject manifest;
        try(var in=Objects.requireNonNull(((JavaPlugin)plugin).getResource("recipes.json"));var reader=new InputStreamReader(in,StandardCharsets.UTF_8)){manifest=JsonParser.parseReader(reader).getAsJsonObject();}
        catch(Exception error){throw new IllegalStateException(error);}
        for(var e:manifest.getAsJsonObject("items").entrySet())items.put(e.getKey(),stack(e.getValue().getAsJsonObject().getAsJsonObject("stack")));
        try{bookCraftability=plugin.getClass().getClassLoader().loadClass("io.farmsteadfeast.RecipeBookVisuals").getDeclaredMethod("canCraft",net.minecraft.world.item.crafting.Recipe.class,ItemStack[].class);bookCraftability.setAccessible(true);}catch(ReflectiveOperationException error){throw new IllegalStateException(error);}
        for(var entry:manifest.getAsJsonArray("recipes")){
            var row=entry.getAsJsonObject();var recipe=Bukkit.getRecipe(NamespacedKey.fromString(row.get("recipe").getAsString()));
            String group=recipe instanceof ShapedRecipe r?r.getGroup():recipe instanceof ShapelessRecipe r?r.getGroup():recipe instanceof CookingRecipe<?> r?r.getGroup():"";
            check(group.equals(row.has("group")?row.get("group").getAsString():"farmstead_feast:"+row.get("canonical_output").getAsString().replace(':','/')),"Native recipe alternatives share canonical output group "+row.get("source_recipe"));
        }
        for(var e:manifest.getAsJsonArray("recipes")){
            JsonObject row=e.getAsJsonObject();
            validatedRecipes.add(row.get("source_recipe").getAsString());
            var recipe=Bukkit.getRecipe(NamespacedKey.fromString(row.get("recipe").getAsString()));check(recipe!=null,"Recipe exists "+row.get("recipe"));
            if(row.get("type").getAsString().contains("crafting_")){
                craft(row,matrix(row,-1,null));
                List<JsonArray> groups=new ArrayList<>();
                if(row.has("pattern"))for(var v:row.getAsJsonObject("keys").entrySet())groups.add(v.getValue().getAsJsonArray());
                else for(var v:row.getAsJsonArray("ingredient_groups"))groups.add(v.getAsJsonArray());
                for(int g=0;g<groups.size();g++)for(var v:groups.get(g))craft(row,matrix(row,g,v.getAsString()));
                ItemStack[] renamed=matrix(row,-1,null);
                for(var value:renamed)if(value!=null)value.editMeta(m->m.customName(net.kyori.adventure.text.Component.text("Ingredient")));
                craft(row,renamed);
            }else{
                thermal.add(row);var cooking=(CookingRecipe<?>)recipe;
                check(Math.abs(cooking.getExperience()-row.get("experience").getAsFloat())<0.00001,"Source experience");
                String input=row.getAsJsonArray("ingredient_groups").get(0).getAsJsonArray().get(0).getAsString();
                for(var v:row.getAsJsonArray("ingredient_groups").get(0).getAsJsonArray()){
                    var ingredient=items.get(v.getAsString()).clone();ingredient.editMeta(m->m.customName(net.kyori.adventure.text.Component.text("Renamed")));
                    check(cooking.getInputChoice().test(ingredient),"Renamed custom heating input accepted");
                    if(!v.getAsString().startsWith("minecraft:"))check(!cooking.getInputChoice().test(new ItemStack(ingredient.getType())),"Plain carrier rejected");
                }
            }
        }
        doughChecks(manifest);
        cuttingDispenserChecks();
        milkRecoveryChecks(manifest);
        cratePackingChecks(manifest);
        World world=Bukkit.getWorlds().getFirst();world.setStorm(false);world.setThundering(false);world.getChunkAt(0,0).addPluginChunkTicket(this);
        world.setChunkForceLoaded(0,0,true);
        // Player probes change chunk tickets. Let the fixture reach ticking status before timing furnaces.
        Bukkit.getScheduler().runTaskLater(this,()->guarded(()->heatingChecks(world)),20);
    }
    void heatingChecks(World world){
        for(int index=0;index<thermal.size();index++){
            JsonObject row=thermal.get(index);int x=(index%8)*2,z=(index/8)*2;
            var block=world.getBlockAt(x,80,z);world.getBlockAt(x,79,z).setType(Material.STONE);block.setType(Material.AIR);
            String type=row.get("type").getAsString();int ticks=row.get("cooking_ticks").getAsInt();
            String input=row.getAsJsonArray("ingredient_groups").get(0).getAsJsonArray().get(0).getAsString();
            if(type.endsWith("campfire_cooking")){
                block.setType(Material.CAMPFIRE);Campfire camp=(Campfire)block.getState();camp.setItem(0,items.get(input).asOne());camp.setCookTime(0,0);camp.setCookTimeTotal(0,ticks);camp.update();
                Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{
                    check(((Campfire)block.getState()).getItem(0)!=null,"Campfire respects source duration");
                }),ticks-1);
                Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{
                    check(((Campfire)block.getState()).getItem(0)==null,"Native campfire consumed custom input");
                    var expected=items.get(row.get("canonical_output").getAsString());
                    check(world.getNearbyEntities(block.getLocation().add(.5,1,.5),1.2,2,1.2).stream().anyMatch(e->e instanceof Item item&&item.getItemStack().isSimilar(expected)),"Native campfire canonical result");
                }),ticks+2);
            }else{
                block.setType(type.endsWith("smoking")?Material.SMOKER:type.endsWith("blasting")?Material.BLAST_FURNACE:Material.FURNACE);Furnace furnace=(Furnace)block.getState();furnace.getInventory().setSmelting(items.get(input).asQuantity(2));furnace.getInventory().setFuel(new ItemStack(Material.COAL));
                Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{
                    var current=(Furnace)block.getState();check(current.getCookTimeTotal()==ticks,"Native station actual duration");check(current.getInventory().getResult()==null,"No premature heating output");
                }),ticks-1);
                Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{
                    var current=(Furnace)block.getState();var output=current.getInventory().getResult();
                    check(output!=null&&output.isSimilar(items.get(row.get("canonical_output").getAsString())),"Native furnace/smoker canonical output "+row.get("source_recipe")+" actual="+output+" cook="+current.getCookTime()+"/"+current.getCookTimeTotal());
                    check(output.getAmount()==row.get("quantity").getAsInt(),"One native batch yield");
                    check(current.getRecipeUsedCount(NamespacedKey.fromString(row.get("recipe").getAsString()))==1,"Native recipe XP bookkeeping");
                }),ticks+2);
            }
        }
        asyncGenerationCheck();
        Bukkit.getScheduler().runTaskLater(this,()->guarded(this::finish),630);
    }
    void bookChecks(){
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();
        var profile=new com.mojang.authlib.GameProfile(UUID.randomUUID(),"BookProbe");
        var player=new net.minecraft.server.level.ServerPlayer(server,server.overworld(),profile,net.minecraft.server.level.ClientInformation.createDefault());
        var packets=new ArrayList<net.minecraft.network.protocol.Packet<?>>();
        var connection=new net.minecraft.network.Connection(net.minecraft.network.protocol.PacketFlow.SERVERBOUND){
            @Override public void send(net.minecraft.network.protocol.Packet<?> packet){packets.add(packet);}
            @Override public void send(net.minecraft.network.protocol.Packet<?> packet,io.netty.channel.ChannelFutureListener listener){packets.add(packet);}
            @Override public void send(net.minecraft.network.protocol.Packet<?> packet,io.netty.channel.ChannelFutureListener listener,boolean flush){packets.add(packet);}
        };
        connection.channel=new io.netty.channel.embedded.EmbeddedChannel();
        player.connection=new net.minecraft.server.network.ServerGamePacketListenerImpl(server,connection,player,net.minecraft.server.network.CommonListenerCookie.createInitial(profile,false));
        server.getPlayerList().getPlayers().add(player);
        server.getPlayerList().getPlayersByUUID().put(player.getUUID(),player);
        player.setPos(0,90,0);server.overworld().addNewPlayer(player);
        // Direct player source exercises the original functions and captures real dialog packets.
        var source=player.createCommandSourceStack().withPermission(server.createCommandSourceStack().permissions());
        server.getCommands().performPrefixedCommand(source,"scoreboard players set @s cnk.uid 717171");
        server.getCommands().performPrefixedCommand(source,"data modify storage cnk:cookbook database.717171 set value {\"item.minecraft.kelp\":true,\"item.farmstead_feast.fennel_seeds\":true}");
        net.minecraft.advancements.triggers.CriteriaTriggers.TICK.trigger(player);
        server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/database/get/main");
        var migrated=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("database");
        check(migrated.getCompoundOrEmpty("player_data").getBooleanOr("item.farmstead_feast.fennel_seeds",false),"CNK login migration preserves existing FSF discoveries under UUID keys");
        check(!server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:cookbook")).getCompoundOrEmpty("database").contains("717171"),"CNK migration retires the old numeric database key");
        server.getCommands().performPrefixedCommand(source,"loot replace entity @s weapon.mainhand loot cnk:other/cookbook");
        for(int attempt=0;attempt<3;attempt++){
            packets.clear();
            server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/check");
            check(packets.stream().anyMatch(p->p.getClass().getSimpleName().equals("ClientboundShowDialogPacket")),"Cookbook sends a dialog on open "+attempt+" packets="+packets.stream().map(p->p.getClass().getSimpleName()).toList());
        }
        mushroomDiscoveryChecks(player);
        milestoneChecks(player,source);
        feastDiscoveryChecks(player,source,packets);
        server.getCommands().performPrefixedCommand(source,"loot replace entity @s weapon.mainhand loot cnk:other/cookbook");
        int pageCount=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.dummy").getScore("$global_cookbook_page").getScore();
        var registeredBook=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:cookbook"));
        var lookup=registeredBook.getCompoundOrEmpty("page_lookup");
        try(var in=((JavaPlugin)Bukkit.getPluginManager().getPlugin("FarmsteadFeast")).getResource("cookbook-pages.json");var reader=new InputStreamReader(in,StandardCharsets.UTF_8)){
            for(var name:JsonParser.parseReader(reader).getAsJsonArray())check(lookup.contains(name.getAsString()),"Public addon page exists in cookbook lookup: "+name.getAsString());
        }catch(IOException error){throw new UncheckedIOException(error);}
        int seedPage=lookup.getIntOr("farmstead_feast.crop_seeds",-1);
        check(seedPage==4&&lookup.getIntOr("crop_seeds",-1)==2&&lookup.getIntOr("foraging",-1)==3,"FSF seeds follow both original CNK front pages through the public hook");
        check(registeredBook.getCompoundOrEmpty("pages").getCompoundOrEmpty(Integer.toString(seedPage)).getListOrEmpty("ingredients").size()==19,"FSF seed page retains all nineteen independent ingredient slots");
        for(int page=1;page<pageCount;page++){
            server.getCommands().performPrefixedCommand(source,"scoreboard players set @s cnk.cookbook_current_page "+page);
            packets.clear();server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/open");
            check(packets.stream().anyMatch(p->p instanceof net.minecraft.network.protocol.common.ClientboundShowDialogPacket),"Every cookbook page sends a fresh dialog: "+page+" state="+server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("cookbook"));
            if(page==seedPage){
                var seedData=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("cookbook").getCompoundOrEmpty("data");
                check(seedData.getStringOr("slot_19","").equals("item.farmstead_feast.fennel_seeds"),"Seed page resolves its nineteenth migrated discovery slot");
                check(seedData.getStringOr("slot_5","").equals("item.cnk.unknown"),"Seed page leaves an undiscovered seed hidden");
            }
            String tool=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("cookbook").getCompoundOrEmpty("current_page").getStringOr("tool","");
            check(!List.of("cnk.crafting_table","cnk.furnace","cnk.smoker").contains(tool),"Native recipe-book station omitted from cookbook page "+page+" tool="+tool);
            var pageData=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("cookbook");
            if(page==390)try{java.nio.file.Files.writeString(java.nio.file.Path.of("cookbook-page-390.txt"),pageData.getCompoundOrEmpty("current_page").toString(),StandardCharsets.UTF_8);}catch(IOException e){throw new UncheckedIOException(e);}
            if(pageData.getCompoundOrEmpty("current_page").contains("result_count")&&pageData.getCompoundOrEmpty("current_page").getStringOr("dialog_function","").startsWith("farmstead_feast:")){
                check(pageData.getCompoundOrEmpty("data").getStringOr("source_key","").equals("farmstead_feast.source"),"Custom page has Farmstead Feast source marker "+page);
                check(pageData.getCompoundOrEmpty("data").getStringOr("source_font","").equals("farmstead_feast:book_source"),"Custom page uses Pan source font "+page);
            }
        }
        java.util.function.Consumer<String> eggCommand=c->server.getCommands().performPrefixedCommand(source,c);
        eggCommand.accept("data modify storage farmstead_feast:temp egg_test set from storage cnk:temp database.player_data");
        eggCommand.accept("data modify storage cnk:temp database.player_data set value {\"item.minecraft.blue_egg\":true}");
        eggCommand.accept("data modify storage cnk:temp cookbook.current_page set value {page_name:\"item.farmstead_feast.test\",static_title:true,ingredients:[{key:\"item.minecraft.egg\",font:\"cnk.book:icons\",representative:\"item.minecraft.egg\",alternatives:[{key:\"item.minecraft.egg\",font:\"cnk.book:icons\"},{key:\"item.minecraft.blue_egg\",font:\"farmstead_feast:icons\"},{key:\"item.minecraft.brown_egg\",font:\"farmstead_feast:icons\"}]},{key:\"item.minecraft.stone\",font:\"cnk.book:icons\"}]}");
        eggCommand.accept("data modify storage cnk:temp cookbook.data set value {slot_1:\"item.cnk.unknown\",slot_2:\"item.cnk.unknown\"}");eggCommand.accept("scoreboard players set $ingredient_count cnk.dummy 2");eggCommand.accept("function cnk:cookbook/resolve_ingredients");
        var eggState=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp"));
        check(eggState.getCompoundOrEmpty("cookbook").getCompoundOrEmpty("data").getStringOr("slot_1","").equals("item.minecraft.egg"),"Interchangeable egg renders normal Egg when only blue Egg is discovered");
        check(!eggState.getCompoundOrEmpty("database").getCompoundOrEmpty("player_data").contains("item.minecraft.egg"),"Normal Egg representative never grants another ingredient discovery");
        eggCommand.accept("data modify storage cnk:temp database.player_data set from storage farmstead_feast:temp egg_test");
        discoveryNavigationChecks(player,source,packets);
        // Use a real registered page and real trigger dispatch, including slots added by FSF.
        String linkKey=lookup.keySet().stream().filter(k->k.startsWith("item.") && lookup.getIntOr(k,0)>=5).sorted().findFirst().orElseThrow();
        int linkPage=lookup.getIntOr(linkKey,-1);
        String seedPath="pages."+seedPage;
        eggCommand.accept("data modify storage farmstead_feast:temp reference_page_backup set from storage cnk:cookbook "+seedPath);
        eggCommand.accept("function cnk:cookbook/database/set/main {flag:\""+linkKey+"\"}");
        var linkIngredients=new ArrayList<String>();
        for(int slot=0;slot<19;slot++)linkIngredients.add(slot==0?"{key:\"item.minecraft.stone\",font:\"cnk.book:icons\",alternatives:[{key:\""+linkKey+"\",font:\"cnk.book:icons\"}]}":"{key:\""+linkKey+"\",font:\"cnk.book:icons\"}");
        eggCommand.accept("data modify storage cnk:cookbook "+seedPath+".ingredients set value ["+String.join(",",linkIngredients)+"]");
        for(int slot=1;slot<=19;slot++){
            eggCommand.accept("scoreboard players set @s cnk.cookbook_current_page "+seedPage);
            eggCommand.accept("scoreboard players reset @s cnk.cookbook_previous_page");
            eggCommand.accept("function cnk:cookbook/open");
            check(server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("cookbook").getCompoundOrEmpty("current_page").getListOrEmpty("ingredients").getCompoundOrEmpty(slot-1).getStringOr("key","").equals(linkKey),"Rendered ingredient resolves linked key in slot "+slot);
            eggCommand.accept("data remove storage cnk:temp cookbook");
            eggCommand.accept("data modify storage cnk:temp database.player_data set value {}");
            eggCommand.accept("trigger cnk.cookbook_buttons set 991"+slot);
            eggCommand.accept("function cnk:cookbook/buttons/switch");
            check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.cookbook_current_page").getScore(player.getScoreboardName()).getScore()==linkPage,"Ingredient reference navigates to rendered recipe in slot "+slot);
            eggCommand.accept("trigger cnk.cookbook_buttons set 9931");
            eggCommand.accept("function cnk:cookbook/buttons/switch");
            check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.cookbook_current_page").getScore(player.getScoreboardName()).getScore()==seedPage,"Ingredient return restores original recipe in slot "+slot);
        }
        eggCommand.accept("data modify storage cnk:cookbook "+seedPath+" set from storage farmstead_feast:temp reference_page_backup");
        eggCommand.accept("data remove storage farmstead_feast:temp reference_page_backup");
        server.getCommands().performPrefixedCommand(source,"data remove storage cnk:cookbook database");
        packets.clear();server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/check");
        check(packets.stream().anyMatch(p->p.getClass().getSimpleName().equals("ClientboundShowDialogPacket")),"Cookbook recovers a missing per-player database");
        var listenerType=Bukkit.getPluginManager().getPlugin("FarmsteadFeast").getClass().getClassLoader();
        try{
            // Fresh listeners let each hand/book run synchronously while preserving the real event path.
            reportedRegressionChecks(player,source);
            breweryChecks(player,source);
            culinaryChallengeChecks(player);
            for(String book:List.of("cookbook","distiller_book","foodie_book"))for(var hand:List.of(org.bukkit.inventory.EquipmentSlot.HAND,org.bukkit.inventory.EquipmentSlot.OFF_HAND)){
                server.getCommands().performPrefixedCommand(source,"loot replace entity @s weapon."+(hand==org.bukkit.inventory.EquipmentSlot.HAND?"mainhand":"offhand")+" loot cnk:other/"+book);
                var type=listenerType.loadClass("io.farmsteadfeast.BookInteractions");var constructor=type.getDeclaredConstructor();constructor.setAccessible(true);var listener=constructor.newInstance();
                var use=type.getDeclaredMethod("use",org.bukkit.event.player.PlayerInteractEvent.class);use.setAccessible(true);
                var event=new org.bukkit.event.player.PlayerInteractEvent(player.getBukkitEntity(),org.bukkit.event.block.Action.RIGHT_CLICK_AIR,player.getBukkitEntity().getInventory().getItem(hand),null,BlockFace.SELF,hand);
                packets.clear();use.invoke(listener,event);
                check(packets.stream().anyMatch(p->p instanceof net.minecraft.network.protocol.common.ClientboundShowDialogPacket),"Native right click opens "+book+" in "+hand+" result="+event.useItemInHand()+" item="+event.getItem());
            }
            placementChecks(player,source);
            feedbackChecks(player,source,packets);
            ovenChecks(player,packets);
            foodServingChecks(player);
            consumerChecks(player,packets);
            netherFoodChecks(player);
            moreFoodChecks(player);
            endFoodChecks(player);
            barbequeFoodChecks(player);
            vintageChecks(player);
            feastChecks(player,packets);
            cropFruitChecks(player);
            cabinetChecks(player);
            crateChecks(player);
            storageBlockChecks(player);
        compostingChecks(player);
        smithingChecks(player);
        backstabbingChecks(player);
        knifeInteractionChecks(player);
        vanillaSoupChecks(player);
        boardManualChecks(player);
        boardLifecycleChecks();
        comparatorChecks();
        farmerChecks();
        tatamiChecks(player);
        riceBaleChecks(player);
        soilColonyChecks(player);
        wildPlantChecks(player);
        wildGenerationChecks(player);
        villageChecks(player);
        matChecks(player);
        basketChecks(player);
        canvasSignChecks(player);
        ropeChecks(player);
        tomatoChecks(player);
        trailsTalesChecks(player);
        rottenTomatoChecks(player);
        tradeChecks(player);
        animalFoodChecks(player);
            recipeBookVisualChecks(player,packets);
            panChallengeChecks(player,source);
        }catch(ReflectiveOperationException error){throw new IllegalStateException(error);}
        connection.channel.close();
        server.getPlayerList().getPlayers().remove(player);server.getPlayerList().getPlayersByUUID().remove(player.getUUID());
        player.discard();
    }
    void milestoneChecks(net.minecraft.server.level.ServerPlayer player,net.minecraft.commands.CommandSourceStack source){
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();var p=player.getBukkitEntity();var world=p.getWorld();
        for(String name:List.of("place_campfire","place_cooking_pot","place_skillet","use_cutting_board","plant_rice","plant_all_crops")){
            var advancement=Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/"+name));check(advancement!=null,"Source gameplay milestone loaded "+name);
            var progress=p.getAdvancementProgress(advancement);for(var key:List.copyOf(progress.getAwardedCriteria()))progress.revokeCriteria(key);
        }
        var all=p.getAdvancementProgress(Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/plant_all_crops")));
        check(all.getRemainingCriteria().size()==19,"Planting challenge retains all nineteen source crops");
        var base=world.getBlockAt(4,94,4);base.getRelative(BlockFace.DOWN).setType(Material.FARMLAND);base.getRelative(BlockFace.UP).setType(Material.AIR);
        for(String crop:List.of("onion","cabbage","rice","tomato")){
            base.setType(crop.equals("rice")?Material.WATER:Material.AIR);base.getRelative(BlockFace.UP).setType(Material.AIR);
            var function=(crop.equals("rice")||crop.equals("tomato")?"cnk:seeds/":"farmstead_feast:crops/")+crop+"/place";
            server.getCommands().performPrefixedCommand(source,"execute positioned 4 94 4 run function "+function);
            check(all.getAwardedCriteria().contains(crop),"Successful custom planting awards only its source crop "+crop);
            check(!all.isDone()&&!all.getAwardedCriteria().contains("pumpkin")&&!all.getAwardedCriteria().contains("wheat"),"Custom sensors do not satisfy vanilla planting criteria "+crop);
            all.revokeCriteria(crop);server.getCommands().performPrefixedCommand(source,"execute positioned 4 94 4 run function "+function);
            check(!all.getAwardedCriteria().contains(crop),"Failed occupied planting does not award progress "+crop);
            server.getCommands().performPrefixedCommand(source,"execute positioned 4 94 4 run kill @e[type=minecraft:item_display,tag=cnk.crop,distance=..1]");
        }
        check(p.getAdvancementProgress(Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/plant_rice"))).isDone(),"Rice placement completes its separate source milestone");
        server.getCommands().performPrefixedCommand(source,"function cnk:cutting_board/cut/on_chef");
        check(p.getAdvancementProgress(Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/use_cutting_board"))).isDone(),"Successful cutting callback completes source milestone");
        base.setType(Material.AIR);base.getRelative(BlockFace.UP).setType(Material.AIR);
        var support=world.getBlockAt(4,85,4);support.setType(Material.STONE);var target=support.getRelative(BlockFace.UP);target.setType(Material.AIR);
        player.setPos(4.5,86,2.5);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);p.getInventory().setItemInMainHand(new ItemStack(Material.CAMPFIRE,2));
        var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(4.5,86,4.5),net.minecraft.core.Direction.UP,new net.minecraft.core.BlockPos(4,85,4),false);
        denyPlacement=true;player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);denyPlacement=false;
        var campfire=p.getAdvancementProgress(Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/place_campfire")));check(!campfire.isDone(),"Protected campfire placement cannot award milestone");
        player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);check(campfire.isDone(),"Native campfire placement completes source milestone");target.setType(Material.AIR);
    }
    void cropFruitChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var type=plugin.getClass().getClassLoader().loadClass("io.farmsteadfeast.CropVisuals");
        var constructor=type.getDeclaredConstructor(org.bukkit.plugin.java.JavaPlugin.class);constructor.setAccessible(true);var visuals=constructor.newInstance(plugin);
        var track=type.getDeclaredMethod("track",org.bukkit.entity.Entity.class);track.setAccessible(true);
        var prevent=type.getDeclaredMethod("preventFruit",org.bukkit.event.block.BlockGrowEvent.class);prevent.setAccessible(true);
        var world=player.getBukkitEntity().getWorld();var stem=world.getBlockAt(12,90,12);var target=stem.getRelative(BlockFace.EAST);
        for(var material:List.of(Material.PUMPKIN_STEM,Material.MELON_STEM)){
            stem.setType(material);var crop=world.spawn(stem.getLocation().add(.5,0,.5),org.bukkit.entity.ItemDisplay.class);crop.addScoreboardTag("cnk.crop");crop.addScoreboardTag("cnk.base_pumpkin");track.invoke(visuals,crop);
            var next=target.getState();next.setType(material==Material.PUMPKIN_STEM?Material.PUMPKIN:Material.MELON);var event=new org.bukkit.event.block.BlockGrowEvent(target,next);prevent.invoke(visuals,event);check(event.isCancelled(),"Owned sensor cannot spawn fruit "+material);
            crop.remove();
            var unowned=constructor.newInstance(plugin);event=new org.bukkit.event.block.BlockGrowEvent(target,next);prevent.invoke(unowned,event);check(!event.isCancelled(),"Ordinary vanilla fruit growth remains allowed "+material);
        }
        stem.setType(Material.MANGROVE_PROPAGULE);var rice=world.spawn(stem.getLocation().add(.5,0,.5),org.bukkit.entity.ItemDisplay.class);rice.addScoreboardTag("cnk.crop");rice.addScoreboardTag("cnk.base_propagule");track.invoke(visuals,rice);
        var preventTree=type.getDeclaredMethod("preventTree",org.bukkit.event.world.StructureGrowEvent.class);preventTree.setAccessible(true);
        var tree=new org.bukkit.event.world.StructureGrowEvent(stem.getLocation(),org.bukkit.TreeType.MANGROVE,false,null,new ArrayList<>());preventTree.invoke(visuals,tree);check(tree.isCancelled(),"Owned rice growth sensor cannot produce a mangrove tree");rice.remove();
        stem.setType(Material.AIR);
    }
    void placementChecks(net.minecraft.server.level.ServerPlayer player,net.minecraft.commands.CommandSourceStack source){
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();var world=Bukkit.getWorlds().getFirst();
        player.setShiftKeyDown(true);player.getBukkitEntity().setGameMode(GameMode.SURVIVAL);
        var block=world.getBlockAt(20,85,20);block.setType(Material.STONE);
        for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.WEST,BlockFace.EAST)){
            var target=block.getRelative(face);target.setType(Material.AIR);
            server.getCommands().performPrefixedCommand(source,"loot replace entity @s weapon.mainhand loot cnk:zzz_secret/pan");
            player.getBukkitEntity().getInventory().getItemInMainHand().setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Picked Pan "+face));var originalPan=player.getBukkitEntity().getInventory().getItemInMainHand().clone();
            var event=new org.bukkit.event.player.PlayerInteractEvent(player.getBukkitEntity(),org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,player.getBukkitEntity().getInventory().getItemInMainHand(),block,face,org.bukkit.inventory.EquipmentSlot.HAND,new org.bukkit.util.Vector(.5,.5,.5));
            Bukkit.getPluginManager().callEvent(event);
            var pans=world.getNearbyEntities(target.getLocation().add(.5,.5,.5),.1,.1,.1).stream().filter(e->e.getScoreboardTags().contains("farmstead_feast.pan")).toList();
            check(pans.size()==1,"Pan places against clicked face "+face);
            check(player.getBukkitEntity().getAdvancementProgress(Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/place_skillet"))).isDone(),"Placed Pan completes source skillet milestone");
            check(player.getBukkitEntity().getInventory().getItemInMainHand().isEmpty(),"Pan consumed once "+face);
            player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);player.getBukkitEntity().getInventory().clear();var pickedPan=new io.papermc.paper.event.player.PlayerPickEntityEvent(player.getBukkitEntity(),pans.getFirst().getPassengers().getFirst(),new ItemStack(Material.BARRIER),false,0,-1);Bukkit.getPluginManager().callEvent(pickedPan);check(pickedPan.isCancelled()&&player.getBukkitEntity().getInventory().getItemInMainHand().isSimilar(originalPan),"Pan entity pick restores exact canonical saved item "+face);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.getBukkitEntity().getInventory().clear();
            for(var pan:pans){for(var passenger:pan.getPassengers())passenger.remove();pan.remove();}
        }
        server.getCommands().performPrefixedCommand(source,"loot replace entity @s weapon.mainhand loot cnk:zzz_secret/pan");
        denyPlacement=true;
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(player.getBukkitEntity(),org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,player.getBukkitEntity().getInventory().getItemInMainHand(),block,BlockFace.UP,org.bukkit.inventory.EquipmentSlot.HAND));
        denyPlacement=false;
        check(!player.getBukkitEntity().getInventory().getItemInMainHand().isEmpty(),"Protection cancellation preserves held Pan");
        check(world.getNearbyEntities(block.getLocation().add(.5,1.5,.5),.1,.1,.1).stream().noneMatch(e->e.getScoreboardTags().contains("farmstead_feast.pan")),"Protection cancellation prevents Pan entity placement");
        player.setShiftKeyDown(false);
    }
    Object field(Object target,String name)throws ReflectiveOperationException{var f=target.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(target);}
    void clearDrops(org.bukkit.Location at){for(var entity:at.getWorld().getNearbyEntities(at,2,3,2))if(entity instanceof Item)entity.remove();}
    List<Item> drops(org.bukkit.Location at){return at.getWorld().getNearbyEntities(at,2,3,2).stream().filter(e->e instanceof Item).map(e->(Item)e).toList();}
    void feastChecks(net.minecraft.server.level.ServerPlayer player,List<net.minecraft.network.protocol.Packet<?>> packets)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var feasts=field(plugin,"feasts");var definitions=(Map<?,?>)field(feasts,"definitions");var loaded=(Map<?,?>)field(feasts,"loaded");
        var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var identity=plugin.getClass().getDeclaredMethod("identity",ItemStack.class);identity.setAccessible(true);
        var p=player.getBukkitEntity();var base=p.getWorld().getBlockAt(30,85,30);base.setType(Material.STONE);var block=base.getRelative(BlockFace.UP);var at=block.getLocation().add(.5,.5,.5);
        p.setGameMode(GameMode.SURVIVAL);player.setShiftKeyDown(false);
        for(var entry:definitions.values()){
            var spec=(JsonObject)entry;String name=spec.get("source").getAsString();boolean pie=spec.get("pie").getAsBoolean();int count=spec.getAsJsonArray("servings").size();var original=((ItemStack)get.invoke(plugin,spec.get("item").getAsString())).asOne();
            p.getInventory().clear();p.getInventory().setItemInMainHand(original.clone());clearDrops(at);
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),base,BlockFace.UP,org.bukkit.inventory.EquipmentSlot.HAND));
            var state=loaded.values().stream().filter(s->{try{return field(s,"block").equals(block);}catch(Exception e){throw new RuntimeException(e);}}).findFirst().orElseThrow();
            check((int)field(state,"remaining")==count,"Whole dish places full source servings "+name);check(p.getInventory().getItemInMainHand().isEmpty(),"Whole dish placement consumes one "+name);
            check(((Map<?,?>)field(field(plugin,"comparators"),"sources")).get(block).equals(count),"Real placed dish publishes source remaining-serving comparator signal "+name);
            p.setGameMode(GameMode.CREATIVE);p.getInventory().clear();var pick=new io.papermc.paper.event.player.PlayerPickBlockEvent(p,block,new ItemStack(Material.PLAYER_HEAD),false,0,-1);Bukkit.getPluginManager().callEvent(pick);check(pick.isCancelled()&&p.getInventory().getItemInMainHand().isSimilar(original),"Feast pick returns its whole canonical item "+name);p.setGameMode(GameMode.SURVIVAL);p.getInventory().clear();
            var serve=feasts.getClass().getDeclaredMethod("serve",state.getClass(),org.bukkit.entity.Player.class,org.bukkit.inventory.EquipmentSlot.class);serve.setAccessible(true);
            if(spec.has("knife_steps")){
                packets.clear();serve.invoke(feasts,state,p,EquipmentSlot.HAND);
                check(packets.stream().anyMatch(packet->packet instanceof net.minecraft.network.protocol.game.ClientboundSetActionBarTextPacket text&&text.text().getString().equals("Cut with knife")),"Whole Hoglin displays knife hint above hotbar");
                check((int)field(state,"remaining")==count,"Knife hint preserves preparation state");
            }
            if(!pie&&!spec.getAsJsonArray("containers").get(0).isJsonNull()){
                serve.invoke(feasts,state,p,org.bukkit.inventory.EquipmentSlot.HAND);check((int)field(state,"remaining")==count,"Empty hand cannot bypass serving bowl "+name);
            }
            if(spec.has("direct_food")){
                var protection=field(plugin,"nourishment");var reset=protection.getClass().getDeclaredMethod("clear",org.bukkit.entity.Player.class);reset.setAccessible(true);reset.invoke(protection,p);
                p.setFoodLevel(20);serve.invoke(feasts,state,p,EquipmentSlot.HAND);check((int)field(state,"remaining")==count,"Full hunger preserves Dumpling Medley");
                p.getInventory().setItemInMainHand(new ItemStack(Material.STICK));p.setFoodLevel(0);serve.invoke(feasts,state,p,EquipmentSlot.HAND);check((int)field(state,"remaining")==count,"Dumpling Medley requires an empty hand");p.getInventory().clear();
                for(int i=count;i>0;i--){p.setFoodLevel(0);p.setSaturation(0);p.removePotionEffect(org.bukkit.potion.PotionEffectType.REGENERATION);serve.invoke(feasts,state,p,EquipmentSlot.HAND);var expected=spec.getAsJsonArray("direct_food").get(i-1).getAsJsonObject().getAsJsonObject("components").getAsJsonObject("minecraft:food");check(p.getFoodLevel()==expected.get("nutrition").getAsInt()&&Math.abs(p.getSaturation()-Math.min(p.getFoodLevel(),expected.get("saturation").getAsFloat()))<.001,"Medley retains source food tier for serving "+i);check(p.getPotionEffect(org.bukkit.potion.PotionEffectType.REGENERATION)!=null,"Every medley bite grants source regeneration");}
                check((int)field(state,"remaining")==0&&!block.isEmpty(),"Medley leaves its empty bowl after seven bites");serve.invoke(feasts,state,p,EquipmentSlot.HAND);check(block.isEmpty()&&drops(at).stream().anyMatch(e->e.getItemStack().getType()==Material.BOWL),"Empty medley returns its bowl");clearDrops(at);continue;
            }
            if(pie){
                p.getInventory().setItemInMainHand((ItemStack)get.invoke(plugin,"cnk:iron_knife"));
                var knife=player.getMainHandItem().copy();
                for(int i=0;i<count;i++)serve.invoke(feasts,state,p,org.bukkit.inventory.EquipmentSlot.HAND);
                check(drops(at).stream().mapToInt(e->e.getItemStack().getAmount()).sum()==count,"Knife cuts yield exact source slice count "+name);
                check(net.minecraft.world.item.ItemStack.isSameItemSameComponents(knife,player.getMainHandItem()),"Pie cutting does not damage source knife "+name);
                check(block.isEmpty(),"Last pie slice removes block "+name);
                clearDrops(at);p.getInventory().setItemInMainHand(original.clone());
                Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),base,BlockFace.UP,org.bukkit.inventory.EquipmentSlot.HAND));
                state=loaded.values().stream().filter(s->{try{return field(s,"block").equals(block);}catch(Exception e){throw new RuntimeException(e);}}).findFirst().orElseThrow();
                p.getInventory().setItemInMainHand(null);var nourish=field(plugin,"nourishment");var clear=nourish.getClass().getDeclaredMethod("clear",org.bukkit.entity.Player.class);clear.setAccessible(true);clear.invoke(nourish,p);p.setFoodLevel(20);
                serve.invoke(feasts,state,p,org.bukkit.inventory.EquipmentSlot.HAND);check((int)field(state,"remaining")==count,"Full hunger cannot eat pie without Nourishment "+name);
                var portion=(ItemStack)get.invoke(plugin,spec.getAsJsonArray("servings").get(count-1).getAsString());int nutrition=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(portion).get(net.minecraft.core.component.DataComponents.FOOD).nutrition();
                p.setFoodLevel(10);serve.invoke(feasts,state,p,org.bukkit.inventory.EquipmentSlot.HAND);check((int)field(state,"remaining")==count-1&&p.getFoodLevel()==Math.min(20,10+nutrition),"Pie bite applies canonical slice nutrition "+name);
                Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockBreakEvent(block,p));check(drops(at).isEmpty(),"Broken partially eaten pie drops no whole pie "+name);
            }else{
                for(int i=count;i>0;i--){
                    p.getInventory().clear();var hand=i%2==0?org.bukkit.inventory.EquipmentSlot.OFF_HAND:org.bukkit.inventory.EquipmentSlot.HAND;var container=spec.getAsJsonArray("containers").get(i-1);if(!container.isJsonNull())p.getInventory().setItem(hand,new ItemStack(Material.BOWL,2));
                    boolean knifeStep=spec.has("knife_steps")&&i>count-spec.get("knife_steps").getAsInt();if(knifeStep){clearDrops(at);p.getInventory().setItem(hand,(ItemStack)get.invoke(plugin,"cnk:iron_knife"));}
                    var interaction=p.getWorld().getEntity((UUID)field(state,"interaction"));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,interaction,hand));
                    check((int)field(state,"remaining")==i-1,"Each click consumes one serving "+name);
                    String expected=spec.getAsJsonArray("servings").get(i-1).getAsString();int actual=0;
                    for(var stack:p.getInventory().getContents())if(stack!=null&&!stack.isEmpty()&&identity.invoke(plugin,stack).equals(expected)){actual+=stack.getAmount();if(!container.isJsonNull())check(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(stack).get(net.minecraft.core.component.DataComponents.USE_REMAINDER)!=null,"Served canonical meal retains source bowl remainder "+name);}
                    if(knifeStep)for(var drop:drops(at))if(identity.invoke(plugin,drop.getItemStack()).equals(expected))actual+=drop.getItemStack().getAmount();
                    check(actual==1,"Source portion sequence and quantity "+name+" stage="+i);
                    if(!container.isJsonNull())check(p.getInventory().getItem(hand).getAmount()==1,"Serving consumes one container in clicked hand "+name);
                }
                if(spec.get("leftovers").getAsBoolean()){
                    check(!block.isEmpty(),"Empty source platter remains "+name);serve.invoke(feasts,state,p,org.bukkit.inventory.EquipmentSlot.HAND);check(block.isEmpty(),"Clicking leftovers clears platter "+name);
                }else check(block.isEmpty(),"Exhausted feast without leftovers vanishes "+name);
            }
        }
        feastLifecycleChecks(p,feasts,get,loaded,base);
    }
    Object placedFeast(org.bukkit.entity.Player p,Block base,ItemStack item,Map<?,?> loaded)throws ReflectiveOperationException{
        p.getInventory().setItemInMainHand(item.clone());Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),base,BlockFace.UP,org.bukkit.inventory.EquipmentSlot.HAND));
        return loaded.values().stream().filter(s->{try{return field(s,"block").equals(base.getRelative(BlockFace.UP));}catch(Exception e){throw new RuntimeException(e);}}).findFirst().orElseThrow();
    }
    void feastLifecycleChecks(org.bukkit.entity.Player p,Object feasts,java.lang.reflect.Method get,Map<?,?> loaded,Block base)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var block=base.getRelative(BlockFace.UP);var at=block.getLocation().add(.5,.5,.5);var original=((ItemStack)get.invoke(plugin,"farmstead_feast:whole_roast_chicken_block")).asOne();original.editMeta(m->m.customName(net.kyori.adventure.text.Component.text("Lunch")));
        clearDrops(at);p.getInventory().clear();p.getInventory().setItemInMainHand(original.clone());denyPlacement=true;
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),base,BlockFace.UP,org.bukkit.inventory.EquipmentSlot.HAND));denyPlacement=false;
        check(block.isEmpty()&&p.getInventory().getItemInMainHand().isSimilar(original),"Cancelled feast placement restores block and original item");
        var state=placedFeast(p,base,original,loaded);denyBreaking=true;Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockBreakEvent(block,p));denyBreaking=false;
        check(!block.isEmpty()&&drops(at).isEmpty(),"Break protection preserves feast and emits no drops");
        p.getInventory().setItemInMainHand(new ItemStack(Material.BOWL,2));denyInteraction=true;
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,p.getWorld().getEntity((UUID)field(state,"interaction")),org.bukkit.inventory.EquipmentSlot.HAND));denyInteraction=false;
        check((int)field(state,"remaining")==4&&p.getInventory().getItemInMainHand().getAmount()==2,"Block interaction protection also guards display-entity serving");
        var serve=feasts.getClass().getDeclaredMethod("serve",state.getClass(),org.bukkit.entity.Player.class,org.bukkit.inventory.EquipmentSlot.class);serve.setAccessible(true);serve.invoke(feasts,state,p,org.bukkit.inventory.EquipmentSlot.HAND);
        loaded.clear();var load=feasts.getClass().getDeclaredMethod("load",Chunk.class);load.setAccessible(true);load.invoke(feasts,block.getChunk());state=loaded.values().stream().findFirst().orElseThrow();
        check((int)field(state,"remaining")==3,"Chunk reload preserves partly served feast");
        var duplicate=p.getWorld().spawn(at,org.bukkit.entity.ItemDisplay.class);duplicate.getPersistentDataContainer().set(new NamespacedKey(plugin,"feast_owner"),org.bukkit.persistence.PersistentDataType.STRING,p.getWorld().getUID()+":"+block.getX()+":"+block.getY()+":"+block.getZ());
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesLoadEvent(block.getChunk(),List.of(duplicate)));
        check(duplicate.isDead()&&p.getWorld().getEntity((UUID)field(state,"display"))!=null,"Late entity loading removes duplicate feast visual and keeps authoritative display");
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockBreakEvent(block,p));
        check(drops(at).size()==2&&drops(at).stream().anyMatch(i->i.getItemStack().getType()==Material.BOWL)&&drops(at).stream().anyMatch(i->i.getItemStack().getType()==Material.BONE_MEAL),"Broken partial roast drops only source leftovers, never a reset whole feast");
        clearDrops(at);state=placedFeast(p,base,original,loaded);base.setType(Material.AIR);var tick=feasts.getClass().getDeclaredMethod("tick");tick.setAccessible(true);tick.invoke(feasts);
        check(block.isEmpty()&&drops(at).size()==1&&drops(at).getFirst().getItemStack().isSimilar(original),"Support loss returns one intact whole feast with custom name");
        clearDrops(at);base.setType(Material.STONE);p.getInventory().setItemInMainHand((ItemStack)get.invoke(plugin,"cnk:roast_dinner"));
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),base,BlockFace.UP,org.bukkit.inventory.EquipmentSlot.HAND));
        check(block.isEmpty(),"Ordinary canonical roast portion cannot be placed into four portions");
        p.setGameMode(GameMode.CREATIVE);state=placedFeast(p,base,original,loaded);check(p.getInventory().getItemInMainHand().getAmount()==1,"Creative feast placement preserves held whole");p.getInventory().setItemInMainHand(new ItemStack(Material.BOWL,2));serve.invoke(feasts,state,p,org.bukkit.inventory.EquipmentSlot.HAND);
        check(p.getInventory().getItemInMainHand().getAmount()==2&&(int)field(state,"remaining")==3,"Creative serving reduces feast but preserves bowl stack");Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockBreakEvent(block,p));check(drops(at).isEmpty(),"Creative feast break drops nothing");p.setGameMode(GameMode.SURVIVAL);
    }
    void consume(org.bukkit.entity.Player p,ItemStack item){Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerItemConsumeEvent(p,item,org.bukkit.inventory.EquipmentSlot.HAND));}
    void discoveryNavigationChecks(net.minecraft.server.level.ServerPlayer actor,net.minecraft.commands.CommandSourceStack source,List<net.minecraft.network.protocol.Packet<?>> packets){
        var server=actor.level().getServer();var storage=server.getCommandStorage();var tempId=net.minecraft.resources.Identifier.parse("cnk:temp");var bookId=net.minecraft.resources.Identifier.parse("cnk:cookbook");
        var pages=storage.get(bookId).getCompoundOrEmpty("pages");var known=new net.minecraft.nbt.CompoundTag();int missing=0;
        for(String number:pages.keySet()){var page=pages.getCompoundOrEmpty(number);if(page.contains("ingredients")&&!page.contains("static_title")){known.putBoolean(page.getStringOr("page_name",""),true);if(Integer.parseInt(number)>5&&(missing==0||Integer.parseInt(number)<missing))missing=Integer.parseInt(number);}}
        check(missing>5,"Discovery navigation has a real recipe page fixture");
        var temp=storage.get(tempId);var database=temp.getCompoundOrEmpty("database");database.put("player_data",known);temp.put("database",database);storage.set(tempId,temp);
        for(String direction:List.of("previous","next"))server.getCommands().performPrefixedCommand(source,"scoreboard players set @s cnk."+direction+"_incomplete_recipe -1");
        server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/incomplete_recipe/buttons");
        String buttons=storage.get(tempId).getCompoundOrEmpty("cookbook").getCompoundOrEmpty("data").toString();
        check(buttons.contains("9903")&&buttons.contains("9904"),"Completed book always retains both real trigger links");
        server.getCommands().performPrefixedCommand(source,"scoreboard players set @s cnk.cookbook_current_page 5");
        server.getCommands().performPrefixedCommand(source.withSuppressedOutput(),"scoreboard players enable @s cnk.cookbook_buttons");packets.clear();server.getCommands().performPrefixedCommand(source,"trigger cnk.cookbook_buttons set 9903");server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/buttons/switch");server.getCommands().performPrefixedCommand(source,"trigger cnk.cookbook_buttons set 9904");server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/buttons/switch");
        var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.cookbook_current_page");
        check(objective.getScore(actor.getScoreboardName()).getScore()==5,"Completed-book discovery clicks are harmless no-ops");
        try{
            var filter=Bukkit.getPluginManager().getPlugin("FarmsteadFeast").getClass().getClassLoader().loadClass("io.farmsteadfeast.RecipeBookVisuals").getDeclaredMethod("quietFeedback",net.minecraft.network.chat.Component.class);filter.setAccessible(true);
            // The fake connection captures sends before the real outbound suppression pipeline.
            for(var packet:packets)if(packet instanceof net.minecraft.network.protocol.game.ClientboundSystemChatPacket chat)check((boolean)filter.invoke(null,chat.content()),"No unsuppressed feedback or errors from no-op discovery clicks: "+chat.content());
        }catch(ReflectiveOperationException error){throw new RuntimeException(error);}
        known.remove(pages.getCompoundOrEmpty(Integer.toString(missing)).getStringOr("page_name",""));temp=storage.get(tempId);database=temp.getCompoundOrEmpty("database");database.put("player_data",known);temp.put("database",database);storage.set(tempId,temp);
        server.getCommands().performPrefixedCommand(source,"scoreboard players set @s cnk.next_incomplete_recipe -1");server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/buttons/next_incomplete_recipe");
        check(objective.getScore(actor.getScoreboardName()).getScore()==missing,"Fresh next scan finds newly undiscovered page "+missing+" actual="+objective.getScore(actor.getScoreboardName()).getScore());
        temp=storage.get(tempId);database=temp.getCompoundOrEmpty("database");database.put("player_data",known);temp.put("database",database);storage.set(tempId,temp);
        server.getCommands().performPrefixedCommand(source,"scoreboard players set @s cnk.cookbook_current_page "+(missing+1));server.getCommands().performPrefixedCommand(source,"scoreboard players set @s cnk.previous_incomplete_recipe -1");server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/buttons/previous_incomplete_recipe");
        check(objective.getScore(actor.getScoreboardName()).getScore()==missing,"Fresh previous scan finds a newly undiscovered page despite completed cache");

    }
    void vintageChecks(net.minecraft.server.level.ServerPlayer actor)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var jars=field(plugin,"fermentingJars");var world=Bukkit.getWorlds().getFirst();var block=world.getBlockAt(63,88,63);block.getRelative(BlockFace.DOWN).setType(Material.STONE);block.setType(Material.PLAYER_HEAD);
        var itemMethod=plugin.getClass().getDeclaredMethod("item",String.class);itemMethod.setAccessible(true);var item=(ItemStack)itemMethod.invoke(plugin,"farmstead_feast:fermenting_jar");
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockPlaceEvent(block,block.getState(),block.getRelative(BlockFace.DOWN),item,actor.getBukkitEntity(),true,org.bukkit.inventory.EquipmentSlot.HAND));
        var loaded=(Map<?,?>)field(jars,"loaded");var jar=loaded.values().stream().filter(o->{try{return field(o,"block").equals(block);}catch(Exception e){throw new RuntimeException(e);}}).findFirst().orElseThrow();var inv=((InventoryHolder)jar).getInventory();
        var tick=jars.getClass().getDeclaredMethod("tick",jar.getClass());tick.setAccessible(true);var save=jars.getClass().getDeclaredMethod("save",jar.getClass());save.setAccessible(true);int[] slots={1,2,3,10,11,12};
        JsonArray rows;try(var in=((JavaPlugin)plugin).getResource("recipes.json");var reader=new InputStreamReader(in,StandardCharsets.UTF_8)){rows=JsonParser.parseReader(reader).getAsJsonObject().getAsJsonArray("fermenting_jar");}catch(IOException e){throw new UncheckedIOException(e);}
        check(rows.size()==11,"All eleven cooking fermentation recipes are installed");
        for(var value:rows){var row=value.getAsJsonObject();for(int s:slots)inv.setItem(s,null);for(int s:new int[]{7,23,24,25})inv.setItem(s,null);setField(jar,"meal",null);setField(jar,"saved",null);setField(jar,"progress",0);
            var ready=jars.getClass().getDeclaredMethod("ready",jar.getClass());ready.setAccessible(true);check(!(boolean)ready.invoke(jars,jar),"Empty jar has no completed-batch indicator");
            int i=0;for(var group:row.getAsJsonArray("ingredient_groups"))inv.setItem(slots[i++],((ItemStack)itemMethod.invoke(plugin,group.getAsJsonArray().get(0).getAsString())).asQuantity(2));
            if(!row.get("serving_container").isJsonNull()){
                tick.invoke(jars,jar);check((int)field(jar,"progress")==0,"Jar waits for recipe container "+row.get("source_recipe"));inv.setItem(23,((ItemStack)itemMethod.invoke(plugin,row.get("serving_container").getAsString())).asQuantity(2));
            }
            var sync=jars.getClass().getDeclaredMethod("entities",jar.getClass());sync.setAccessible(true);sync.invoke(jars,jar);
            var root=world.getEntity((UUID)field(jar,"display"));var shown=root.getPassengers().stream().filter(e->e instanceof org.bukkit.entity.ItemDisplay).map(e->(org.bukkit.entity.ItemDisplay)e).toList();
            check(shown.size()==row.getAsJsonArray("ingredient_groups").size(),"Jar displays one model per occupied ingredient slot "+row.get("source_recipe"));
            check(shown.stream().allMatch(d->d.getItemStack().getAmount()==1&&d.getItemDisplayTransform()==org.bukkit.entity.ItemDisplay.ItemDisplayTransform.FIXED),"Jar ingredient models retain fixed flat item context");
            sync.invoke(jars,jar);check(root.getPassengers().size()==shown.size(),"Unchanged jar visuals do not create duplicate entities");
            int duration=row.get("cooking_ticks").getAsInt();
            if(row.get("source_recipe").getAsString().contains("overnight_oats")){
                check(duration==1200,"Overnight oats source fermentation lasts sixty seconds at 20 TPS");save.invoke(jars,jar);
                try{java.nio.file.Files.writeString(java.nio.file.Path.of("fermenting-jar-visual-state.json"),((Skull)block.getState()).getPersistentDataContainer().get(new NamespacedKey(plugin,"fermenting_jar_state"),org.bukkit.persistence.PersistentDataType.STRING),StandardCharsets.UTF_8);}catch(IOException e){throw new UncheckedIOException(e);}
                for(int t=1;t<=duration;t++){tick.invoke(jars,jar);save.invoke(jars,jar);if(t<duration)check(inv.getItem(25)==null&&(int)field(jar,"progress")==t,"Overnight oats progresses continuously with ordinary persistence, tick "+t);}
            }else{setField(jar,"progress",duration-2);tick.invoke(jars,jar);check(inv.getItem(25)==null,"No premature ferment output "+row.get("source_recipe"));tick.invoke(jars,jar);}
            check((boolean)ready.invoke(jars,jar),"Completed jar keeps its indicator while output remains");
            if(inv.getItem(24)!=null){var primary=inv.getItem(25);inv.setItem(25,null);check((boolean)ready.invoke(jars,jar),"Secondary output alone keeps the completion indicator");inv.setItem(25,primary);}
            var expected=stack(row.getAsJsonObject("stack"));check(inv.getItem(25)!=null&&inv.getItem(25).isSimilar(expected)&&inv.getItem(25).getAmount()==row.get("quantity").getAsInt(),"Exact cold fermentation output "+row.get("source_recipe"));
            for(int s:slots)if(inv.getItem(s)!=null)check(inv.getItem(s).getAmount()==1,"Jar consumes one per source slot "+row.get("source_recipe"));
            if(row.get("source_recipe").getAsString().contains("vinegar"))check(world.getNearbyEntities(block.getLocation().add(.5,.5,.5),1,1,1).stream().noneMatch(e->e instanceof Item drop&&(drop.getItemStack().getType()==Material.GLASS_BOTTLE||drop.getItemStack().isSimilar(items.get("farmstead_feast:mason_jar")))),"Fermenting vinegar does not duplicate retained glass containers");
            if(row.has("secondary_stack")){var side=stack(row.getAsJsonObject("secondary_stack"));check(inv.getItem(24)!=null&&inv.getItem(24).isSimilar(side)&&inv.getItem(24).getAmount()==side.getAmount(),"Jar preserves secondary output "+row.get("source_recipe"));}
            if(!row.get("serving_container").isJsonNull())check(inv.getItem(23).getAmount()==1,"Jar consumes one bowl at completion");
            save.invoke(jars,jar);setField(jar,"progress",123);save.invoke(jars,jar);var before=inv.getItem(slots[0]).clone();inv.setItem(slots[0],null);save.invoke(jars,jar);check((int)field(jar,"progress")==0,"Changing jar inputs resets progress");inv.setItem(slots[0],before);validatedRecipes.add(row.get("source_recipe").getAsString());
        }
        var row=rows.asList().stream().map(JsonElement::getAsJsonObject).filter(r->r.has("secondary_stack")).findFirst().orElseThrow();for(int s:slots)inv.setItem(s,null);for(int s:new int[]{7,23,24,25})inv.setItem(s,null);setField(jar,"meal",null);setField(jar,"saved",null);
        int n=0;for(var group:row.getAsJsonArray("ingredient_groups"))inv.setItem(slots[n++],((ItemStack)itemMethod.invoke(plugin,group.getAsJsonArray().get(0).getAsString())).asOne());inv.setItem(24,new ItemStack(Material.STONE,64));setField(jar,"progress",row.get("cooking_ticks").getAsInt()-1);tick.invoke(jars,jar);check(inv.getItem(25)==null&&inv.getItem(slots[0])!=null,"Full secondary slot prevents ingredient consumption");check((int)field(jar,"progress")==row.get("cooking_ticks").getAsInt()-1,"Blocked jar retains fermentation progress");
        inv.setItem(24,null);inv.setItem(25,new ItemStack(Material.STONE,64));tick.invoke(jars,jar);check(inv.getItem(slots[0])!=null&&field(jar,"meal")==null,"Full primary output prevents fermentation consumption");inv.setItem(25,null);inv.setItem(24,stack(row.getAsJsonObject("secondary_stack")));save.invoke(jars,jar);setField(jar,"progress",27);save.invoke(jars,jar);var skull=(Skull)block.getState();String state=skull.getPersistentDataContainer().get(new NamespacedKey(plugin,"fermenting_jar_state"),org.bukkit.persistence.PersistentDataType.STRING);check(JsonParser.parseString(state).getAsJsonObject().getAsJsonArray("items").size()==10,"Jar persists every slot including secondary output");
        var close=jars.getClass().getDeclaredMethod("close");close.setAccessible(true);close.invoke(jars);var load=jars.getClass().getDeclaredMethod("load",org.bukkit.Chunk.class);load.setAccessible(true);load.invoke(jars,block.getChunk());jar=((Map<?,?>)field(jars,"loaded")).values().stream().filter(o->{try{return field(o,"block").equals(block);}catch(Exception e){throw new RuntimeException(e);}}).findFirst().orElseThrow();check((int)field(jar,"progress")==27&&((InventoryHolder)jar).getInventory().getItem(24)!=null,"Jar progress and byproduct survive reload");
        var jarDisplay=world.getEntity((UUID)field(jar,"display"));var jarChildren=List.copyOf(jarDisplay.getPassengers());
        actor.getBukkitEntity().breakBlock(block);check(!((Map<?,?>)field(jars,"loaded")).values().contains(jar),"Jar breaks and removes its owned runtime state");
        check(jarChildren.stream().noneMatch(org.bukkit.entity.Entity::isValid),"Breaking a jar removes every ingredient display");
        var crates=field(plugin,"crates");var colonies=field(plugin,"colonies");var bush=world.getBlockAt(64,88,63);bush.getRelative(BlockFace.DOWN).setType(Material.GRASS_BLOCK);bush.setType(Material.AIR);
        var create=crates.getClass().getDeclaredMethod("create",Block.class,String.class,ItemStack.class,BlockFace.class,boolean.class);create.setAccessible(true);create.invoke(crates,bush,"gearo_berry",itemMethod.invoke(plugin,"farmstead_feast:gearo_berry"),BlockFace.UP,false);
        var setAge=colonies.getClass().getDeclaredMethod("setAge",Block.class,int.class);setAge.setAccessible(true);var age=colonies.getClass().getDeclaredMethod("age",Block.class);age.setAccessible(true);var use=colonies.getClass().getDeclaredMethod("use",Block.class,org.bukkit.entity.Player.class,org.bukkit.inventory.EquipmentSlot.class);use.setAccessible(true);setAge.invoke(colonies,bush,0);
        var player=actor.getBukkitEntity();player.setGameMode(GameMode.SURVIVAL);player.getInventory().setItemInMainHand(new ItemStack(Material.BONE_MEAL,4));
        for(int stage=1;stage<=4;stage++){check((boolean)use.invoke(colonies,bush,player,org.bukkit.inventory.EquipmentSlot.HAND),"Gearo accepts bonemeal at stage "+stage);check((int)age.invoke(colonies,bush)==stage,"Gearo has all five source ages");}
        player.getInventory().setItemInMainHand(null);check((boolean)use.invoke(colonies,bush,player,org.bukkit.inventory.EquipmentSlot.HAND),"Mature Gearo can be picked empty-handed");check((int)age.invoke(colonies,bush)==2,"Picking Gearo retains the bush at source age two");
        player.breakBlock(bush);

    }
    void barbequeFoodChecks(net.minecraft.server.level.ServerPlayer actor)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var p=actor.getBukkitEntity();p.setGameMode(GameMode.SURVIVAL);p.getInventory().clear();
        var raw=(ItemStack)get.invoke(plugin,"farmstead_feast:raw_beef_skewer");var nativeRaw=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(raw);check(!nativeRaw.has(net.minecraft.core.component.DataComponents.FOOD),"Raw barbecue skewers retain source non-edible state");
        var nourish=field(plugin,"nourishment");var clear=nourish.getClass().getDeclaredMethod("clear",org.bukkit.entity.Player.class);clear.setAccessible(true);var remaining=nourish.getClass().getDeclaredMethod("remaining",org.bukkit.entity.Player.class);remaining.setAccessible(true);clear.invoke(nourish,p);
        p.setFoodLevel(5);p.setSaturation(0);p.removePotionEffect(org.bukkit.potion.PotionEffectType.JUMP_BOOST);p.getInventory().setItemInMainHand((ItemStack)get.invoke(plugin,"farmstead_feast:grilled_rabbit_skewer"));actor.startUsingItem(net.minecraft.world.InteractionHand.MAIN_HAND);
        var finish=net.minecraft.world.entity.LivingEntity.class.getDeclaredMethod("completeUsingItem");finish.setAccessible(true);finish.invoke(actor);
        check(p.getFoodLevel()==15&&p.getInventory().getItemInMainHand().getType()==Material.STICK,"Actual barbecue skewer consumption supplies nutrition and returns its stick");
        var jump=p.getPotionEffect(org.bukkit.potion.PotionEffectType.JUMP_BOOST);check(jump!=null&&jump.getDuration()==1800&&jump.getAmplifier()==0,"Rabbit skewer keeps source guaranteed jump boost");p.removePotionEffect(org.bukkit.potion.PotionEffectType.JUMP_BOOST);
        p.setFoodLevel(20);p.getInventory().setItemInMainHand((ItemStack)get.invoke(plugin,"farmstead_feast:burnt_skewer"));actor.startUsingItem(net.minecraft.world.InteractionHand.MAIN_HAND);finish.invoke(actor);
        check(p.getInventory().getItemInMainHand().getType()==Material.STICK&&p.hasPotionEffect(org.bukkit.potion.PotionEffectType.POISON)&&p.hasPotionEffect(org.bukkit.potion.PotionEffectType.NAUSEA),"Burnt skewer remains always edible and applies both source adverse effects");p.removePotionEffect(org.bukkit.potion.PotionEffectType.POISON);p.removePotionEffect(org.bukkit.potion.PotionEffectType.NAUSEA);
        var effects=org.bukkit.event.HandlerList.getRegisteredListeners(plugin).stream().map(org.bukkit.plugin.RegisteredListener::getListener).filter(listener->listener.getClass().getSimpleName().equals("ConsumerEffects")).findFirst().orElseThrow();var consumers=(JsonObject)field(effects,"consumers");
        for(String name:List.of("grilled_potato_skewer","kebab_wrap")){
            var spec=consumers.getAsJsonObject("farmstead_feast:"+name);check(spec.get("nourishment_chance").getAsDouble()==.5,"Barbecue Nourishment retains source fifty-percent probability "+name);var original=spec.get("nourishment_chance");
            try{spec.addProperty("nourishment_chance",0);clear.invoke(nourish,p);consume(p,(ItemStack)get.invoke(plugin,"farmstead_feast:"+name));check((int)remaining.invoke(nourish,p)==0,"Failed Nourishment roll grants no duration "+name);spec.addProperty("nourishment_chance",1);consume(p,(ItemStack)get.invoke(plugin,"farmstead_feast:"+name));check((int)remaining.invoke(nourish,p)==spec.get("nourishment_ticks").getAsInt(),"Successful Nourishment roll keeps source duration "+name);}finally{spec.add("nourishment_chance",original);clear.invoke(nourish,p);}
        }
        p.getInventory().clear();
    }
    void endFoodChecks(net.minecraft.server.level.ServerPlayer actor)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var identity=plugin.getClass().getDeclaredMethod("identity",ItemStack.class);identity.setAccessible(true);var p=actor.getBukkitEntity();
        var item=(ItemStack)get.invoke(plugin,"farmstead_feast:fried_dragon_egg");var food=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item).get(net.minecraft.core.component.DataComponents.FOOD);
        check(food.nutrition()==20&&food.saturation()==20f&&food.canAlwaysEat(),"End dragon egg retains source nutrition and always edible");
        p.setGameMode(GameMode.SURVIVAL);p.getInventory().clear();p.setFoodLevel(10);p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.LEVITATION,1000,1));
        var tea=(ItemStack)get.invoke(plugin,"farmstead_feast:chorus_flower_tea");p.getInventory().setItemInMainHand(tea.asOne());actor.startUsingItem(net.minecraft.world.InteractionHand.MAIN_HAND);
        var finish=net.minecraft.world.entity.LivingEntity.class.getDeclaredMethod("completeUsingItem");finish.setAccessible(true);finish.invoke(actor);
        check(p.getInventory().getItemInMainHand().getType()==Material.GLASS_BOTTLE&&!p.hasPotionEffect(org.bukkit.potion.PotionEffectType.LEVITATION),"Real chorus tea returns bottle and clears levitation");
        var regen=p.getPotionEffect(org.bukkit.potion.PotionEffectType.REGENERATION);check(regen!=null&&regen.getDuration()==100&&regen.getAmplifier()==1,"Real chorus tea keeps source regeneration");
        p.setFireTicks(200);Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerItemConsumeEvent(p,(ItemStack)get.invoke(plugin,"farmstead_feast:chorus_fruit_popsicle"),EquipmentSlot.HAND));check(p.getFireTicks()==0,"End popsicle reuses extinguishing consumption");
        var knife=(ItemStack)get.invoke(plugin,"cnk:iron_knife");var random=new Random(46);
        for(var mobType:List.of(org.bukkit.entity.EntityType.ENDERMAN,org.bukkit.entity.EntityType.ENDERMITE,org.bukkit.entity.EntityType.SHULKER)){
            var mob=p.getWorld().spawnEntity(p.getLocation(),mobType);int harvested=0;
            try{for(boolean hunting:new boolean[]{false,true}){
                p.getInventory().setItemInMainHand(hunting?knife:new ItemStack(Material.STICK));
                var table=Bukkit.getLootTable(NamespacedKey.minecraft("entities/"+mobType.getKey().getKey()));var context=new org.bukkit.loot.LootContext.Builder(mob.getLocation()).lootedEntity(mob).killer(p).build();
                for(int trial=0;trial<32;trial++)for(var drop:table.populateLoot(random,context))if(((String)identity.invoke(plugin,drop)).startsWith("farmstead_feast:")){check(hunting,"End hunting loot requires canonical knife");harvested+=drop.getAmount();}
            }check(harvested>0,"Source End meat obtainable "+mobType);}finally{mob.remove();}
        }
        var dragonTable=Bukkit.getLootTable(NamespacedKey.minecraft("entities/ender_dragon"));
        for(boolean hunting:new boolean[]{false,true}){p.getInventory().setItemInMainHand(hunting?knife:new ItemStack(Material.STICK));var context=new org.bukkit.loot.LootContext.Builder(p.getLocation()).lootedEntity(p).killer(p).build();
            for(int trial=0;trial<8;trial++){int legs=0,meat=0,teeth=0;for(var drop:dragonTable.populateLoot(random,context)){String id=(String)identity.invoke(plugin,drop);if(id.equals("farmstead_feast:dragon_leg"))legs+=drop.getAmount();if(id.equals("farmstead_feast:raw_dragon_meat"))meat+=drop.getAmount();if(id.equals("farmstead_feast:dragon_tooth"))teeth+=drop.getAmount();}
                check(legs==2&&meat>=(hunting?7:5)&&meat<=(hunting?9:7)&&teeth>=(hunting?4:3)&&teeth<=(hunting?6:5),"Source dragon drops preserve base quantities and knife bonuses");}}
        var blocks=field(plugin,"crates");var colonies=field(plugin,"colonies");var create=blocks.getClass().getDeclaredMethod("create",Block.class,String.class,ItemStack.class,BlockFace.class,boolean.class);create.setAccessible(true);
        var use=colonies.getClass().getDeclaredMethod("use",Block.class,org.bukkit.entity.Player.class,EquipmentSlot.class);use.setAccessible(true);var age=colonies.getClass().getDeclaredMethod("age",Block.class);age.setAccessible(true);var forget=blocks.getClass().getDeclaredMethod("forget",Block.class);forget.setAccessible(true);
        var base=p.getWorld().getBlockAt(10,120,10);base.setType(Material.END_STONE,false);var block=base.getRelative(BlockFace.UP);var succulent=(ItemStack)get.invoke(plugin,"farmstead_feast:chorus_succulent");
        create.invoke(blocks,block,"chorus_succulent",succulent,BlockFace.UP,false);p.getInventory().setItemInMainHand(new ItemStack(Material.BONE_MEAL,2));use.invoke(colonies,block,p,EquipmentSlot.HAND);
        check((int)age.invoke(colonies,block)==2&&p.getInventory().getItemInMainHand().getAmount()==1,"Succulent bonemeal on End Stone makes three-cluster and consumes one");
        check(block.getType()==Material.BROWN_MUSHROOM,"Succulent carrier never creates water");check(((org.bukkit.craftbukkit.CraftWorld)p.getWorld()).getHandle().getBlockState(new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ())).getCollisionShape(((org.bukkit.craftbukkit.CraftWorld)p.getWorld()).getHandle(),new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ())).isEmpty(),"Hidden succulent carrier does not cause client collision jitter");
        var count=colonies.getClass().getDeclaredMethod("harvestCount",Block.class);count.setAccessible(true);check((int)count.invoke(colonies,block)==3,"Succulent cluster yields exactly three items");
        forget.invoke(blocks,block);block.setType(Material.AIR,false);base.setType(Material.DIRT,false);create.invoke(blocks,block,"chorus_succulent",succulent,BlockFace.UP,false);use.invoke(colonies,block,p,EquipmentSlot.HAND);check((int)age.invoke(colonies,block)==0&&p.getInventory().getItemInMainHand().getAmount()==1,"Succulent bonemeal does not grow off End Stone");forget.invoke(blocks,block);block.setType(Material.AIR,false);base.setType(Material.AIR,false);
        p.removePotionEffect(org.bukkit.potion.PotionEffectType.REGENERATION);p.removePotionEffect(org.bukkit.potion.PotionEffectType.RESISTANCE);p.getInventory().clear();
    }
    void moreFoodChecks(net.minecraft.server.level.ServerPlayer actor)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var p=actor.getBukkitEntity();
        var nourish=field(plugin,"nourishment");var clear=nourish.getClass().getDeclaredMethod("clear",org.bukkit.entity.Player.class);clear.setAccessible(true);clear.invoke(nourish,p);
        var rice=(ItemStack)get.invoke(plugin,"farmstead_feast:cooked_rice_with_beef");var food=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(rice).get(net.minecraft.core.component.DataComponents.FOOD);
        check(food.nutrition()==14&&Math.abs(food.saturation()-22.4f)<.001,"More Delight preserves source rice food values");
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerItemConsumeEvent(p,rice,org.bukkit.inventory.EquipmentSlot.HAND));
        check(p.getPersistentDataContainer().getOrDefault(new NamespacedKey(plugin,"nourishment_ticks"),org.bukkit.persistence.PersistentDataType.INTEGER,0)==3600,"More Delight uses existing source-duration Nourishment");clear.invoke(nourish,p);
        p.setGameMode(GameMode.SURVIVAL);p.setFoodLevel(10);p.removePotionEffect(org.bukkit.potion.PotionEffectType.REGENERATION);
        var salad=(ItemStack)get.invoke(plugin,"farmstead_feast:chicken_salad");p.getInventory().clear();p.getInventory().setItemInMainHand(salad.asOne());actor.startUsingItem(net.minecraft.world.InteractionHand.MAIN_HAND);
        var finish=net.minecraft.world.entity.LivingEntity.class.getDeclaredMethod("completeUsingItem");finish.setAccessible(true);finish.invoke(actor);
        check(p.getInventory().getItemInMainHand().getType()==Material.BOWL,"Real More Delight salad consumption returns one bowl");
        var regeneration=p.getPotionEffect(org.bukkit.potion.PotionEffectType.REGENERATION);check(regeneration!=null&&regeneration.getDuration()==100&&regeneration.getAmplifier()==0,"Real More Delight salad consumption grants source regeneration");
        p.removePotionEffect(org.bukkit.potion.PotionEffectType.REGENERATION);p.getInventory().clear();
    }
    void netherFoodChecks(net.minecraft.server.level.ServerPlayer actor)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var identity=plugin.getClass().getDeclaredMethod("identity",ItemStack.class);identity.setAccessible(true);
        var p=actor.getBukkitEntity();var knife=(ItemStack)get.invoke(plugin,"cnk:iron_knife");var random=new Random(41);
        var hoglin=p.getWorld().spawn(p.getLocation(),org.bukkit.entity.Hoglin.class);var strider=p.getWorld().spawn(p.getLocation(),org.bukkit.entity.Strider.class);var piglin=p.getWorld().spawn(p.getLocation(),org.bukkit.entity.Piglin.class);
        try{
            for(boolean hunting:new boolean[]{false,true}){
                p.getInventory().setItemInMainHand(hunting?knife:new ItemStack(Material.STICK));
                for(var mob:List.of(hoglin,strider)){
                    var table=Bukkit.getLootTable(NamespacedKey.minecraft("entities/"+mob.getType().getKey().getKey()));
                    var context=new org.bukkit.loot.LootContext.Builder(mob.getLocation()).lootedEntity(mob).killer(p).lootingModifier(0).build();
                    for(int i=0;i<8;i++){
                        int loin=0,hide=0,slice=0;for(var drop:table.populateLoot(random,context)){String id=(String)identity.invoke(plugin,drop);if(id.equals("farmstead_feast:hoglin_loin"))loin+=drop.getAmount();if(id.equals("farmstead_feast:hoglin_hide"))hide+=drop.getAmount();if(id.equals("farmstead_feast:strider_slice"))slice+=drop.getAmount();}
                        if(mob==hoglin){check(loin>=1&&loin<=3,"Hoglin drops source loin quantity");check(hide==(hunting?1:0),"Hoglin hide requires canonical hunting knife");}
                        else check(hunting?slice>=1&&slice<=2:slice==0,"Strider meat requires canonical hunting knife");
                    }
                }
            }
            var barter=Bukkit.getLootTable(NamespacedKey.minecraft("gameplay/piglin_bartering"));var context=new org.bukkit.loot.LootContext.Builder(piglin.getLocation()).lootedEntity(piglin).build();boolean pearl=false;
            for(int i=0;i<256;i++)for(var drop:barter.populateLoot(random,context))if(identity.invoke(plugin,drop).equals("farmstead_feast:propelpearl"))pearl=true;
            check(pearl,"Propelpearl is obtainable through real piglin bartering loot");
            var gelatin=(ItemStack)get.invoke(plugin,"farmstead_feast:magma_gelatin");var nativeGelatin=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(gelatin);
            check(nativeGelatin.get(net.minecraft.core.component.DataComponents.USE_REMAINDER).convertInto().create().is(net.minecraft.world.item.Items.BUCKET),"Gelatin consumption returns empty bucket, never lava");
            p.setFireTicks(0);Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerItemConsumeEvent(p,gelatin,org.bukkit.inventory.EquipmentSlot.HAND));check(p.getFireTicks()==1200,"Magma gelatin preserves source ignition");p.setFireTicks(0);
        }finally{hoglin.remove();strider.remove();piglin.remove();p.getInventory().clear();}
    }
    void consumerChecks(net.minecraft.server.level.ServerPlayer player,List<net.minecraft.network.protocol.Packet<?>> packets)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var soup=(ItemStack)get.invoke(plugin,"farmstead_feast:onion_soup");
        var event=new org.bukkit.event.player.PlayerItemConsumeEvent(player.getBukkitEntity(),soup,org.bukkit.inventory.EquipmentSlot.HAND);
        Bukkit.getPluginManager().callEvent(event);
        check(player.getBukkitEntity().getPersistentDataContainer().getOrDefault(new NamespacedKey(plugin,"nourishment_ticks"),org.bukkit.persistence.PersistentDataType.INTEGER,0)==3600,"FD soup grants 3600 ticks of exhaustion protection");
        check(!player.getBukkitEntity().hasPotionEffect(org.bukkit.potion.PotionEffectType.SATURATION),"Nourishment does not grant vanilla Saturation");
        var p=player.getBukkitEntity();var nourish=field(plugin,"nourishment");var type=nourish.getClass();
        var tick=type.getDeclaredMethod("tick",org.bukkit.entity.Player.class);tick.setAccessible(true);
        var grant=type.getDeclaredMethod("grant",org.bukkit.entity.Player.class,int.class);grant.setAccessible(true);
        var clear=type.getDeclaredMethod("clear",org.bukkit.entity.Player.class);clear.setAccessible(true);
        p.setHealth(p.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue());p.setFoodLevel(20);p.setSaturation(5);p.setExhaustion(3);tick.invoke(nourish,p);
        check(p.getExhaustion()==0,"Nourishment blocks ordinary exhaustion without refilling hunger");
        p.setHealth(10);p.setExhaustion(3);tick.invoke(nourish,p);check(p.getExhaustion()==3,"Nourishment pauses while saturation can heal damage");
        p.setSaturation(0);tick.invoke(nourish,p);check(p.getExhaustion()==0,"Nourishment preserves slow healing without hunger cost");
        grant.invoke(nourish,p,6000);grant.invoke(nourish,p,600);
        var key=new NamespacedKey(plugin,"nourishment_ticks");check(p.getPersistentDataContainer().get(key,org.bukkit.persistence.PersistentDataType.INTEGER)==6000,"Shorter meal preserves longer Nourishment");
        p.getInventory().setItemInMainHand(new ItemStack(Material.BREAD));p.setFoodLevel(20);packets.clear();tick.invoke(nourish,p);
        check(packets.stream().anyMatch(packet->packet instanceof net.minecraft.network.protocol.game.ClientboundSetPlayerInventoryPacket slot&&slot.contents().has(net.minecraft.core.component.DataComponents.FOOD)&&slot.contents().get(net.minecraft.core.component.DataComponents.FOOD).canAlwaysEat()),"Nourished client can attempt eating at full hunger");
        check(!player.getMainHandItem().get(net.minecraft.core.component.DataComponents.FOOD).canAlwaysEat(),"Always-eat visual copy preserves real food components");
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,p.getInventory().getItemInMainHand(),null,BlockFace.SELF,org.bukkit.inventory.EquipmentSlot.HAND));
        check(player.isUsingItem(),"Full-hunger player starts native eating under Nourishment");
        var finish=net.minecraft.world.entity.LivingEntity.class.getDeclaredMethod("completeUsingItem");finish.setAccessible(true);finish.invoke(player);
        check(p.getInventory().getItemInMainHand().isEmpty(),"Full-hunger native consumption consumes exactly one bread");
        clear.invoke(nourish,p);for(var effect:p.getActivePotionEffects())p.removePotionEffect(effect.getType());
        p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.POISON,1200,0));p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.SPEED,1200,0));
        consume(p,(ItemStack)get.invoke(plugin,"cnk:milk_bottle"));check(p.getActivePotionEffects().size()==1,"Milk Bottle removes exactly one milk-curable effect");
        for(var effect:p.getActivePotionEffects())p.removePotionEffect(effect.getType());grant.invoke(nourish,p,600);
        consume(p,(ItemStack)get.invoke(plugin,"cnk:milk_bottle"));check(!p.getPersistentDataContainer().has(key),"Milk Bottle can remove custom Nourishment");
        p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.POISON,1200,0));p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.SPEED,1200,0));
        consume(p,(ItemStack)get.invoke(plugin,"cnk:hot_chocolate"));check(!p.hasPotionEffect(org.bukkit.potion.PotionEffectType.POISON)&&p.hasPotionEffect(org.bukkit.potion.PotionEffectType.SPEED),"Hot Cocoa removes a harmful effect and preserves beneficial effects");
        p.setHealth(10);consume(p,(ItemStack)get.invoke(plugin,"farmstead_feast:melon_juice"));check(p.getHealth()==12,"Melon Juice heals two health points");
        consume(p,(ItemStack)get.invoke(plugin,"cnk:apple_cider"));check(p.getPotionEffect(org.bukkit.potion.PotionEffectType.ABSORPTION).getDuration()==1200,"Apple Cider grants source Absorption duration");
        grant.invoke(nourish,p,600);consume(p,new ItemStack(Material.MILK_BUCKET));check(!p.getPersistentDataContainer().has(key),"Milk bucket clears custom Nourishment");
        p.getPersistentDataContainer().set(key,org.bukkit.persistence.PersistentDataType.INTEGER,1);tick.invoke(nourish,p);check(!p.getPersistentDataContainer().has(key),"Nourishment expires after remaining online ticks");
        var cancelled=new org.bukkit.event.player.PlayerItemConsumeEvent(p,soup,org.bukkit.inventory.EquipmentSlot.HAND);cancelled.setCancelled(true);Bukkit.getPluginManager().callEvent(cancelled);check(!p.getPersistentDataContainer().has(key),"Cancelled consumption grants no Nourishment");
        var feed=(ItemStack)get.invoke(plugin,"farmstead_feast:horse_feed");
        var crafted=Bukkit.craftItemResult(new ItemStack[]{new ItemStack(Material.HAY_BLOCK),new ItemStack(Material.APPLE),new ItemStack(Material.APPLE),new ItemStack(Material.GOLDEN_CARROT),null,null,null,null,null},p.getWorld()).getResult();
        check(crafted.isSimilar(feed)&&crafted.getAmount()==1,"Horse Feed source hay-bale recipe produces one canonical stack");
        for(var entityType:List.of(org.bukkit.entity.EntityType.HORSE,org.bukkit.entity.EntityType.DONKEY,org.bukkit.entity.EntityType.MULE,org.bukkit.entity.EntityType.LLAMA,org.bukkit.entity.EntityType.SKELETON_HORSE,org.bukkit.entity.EntityType.ZOMBIE_HORSE)){
            var horse=(org.bukkit.entity.AbstractHorse)p.getWorld().spawnEntity(p.getLocation(),entityType);horse.setTamed(true);horse.setHealth(1);p.getInventory().setItemInOffHand(feed.asQuantity(2));
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,horse,org.bukkit.inventory.EquipmentSlot.OFF_HAND));
            check(horse.getHealth()==horse.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue(),"Horse Feed heals "+entityType);
            check(horse.getPotionEffect(org.bukkit.potion.PotionEffectType.SPEED).getAmplifier()==1&&horse.getPotionEffect(org.bukkit.potion.PotionEffectType.JUMP_BOOST).getDuration()==6000,"Horse Feed source buffs "+entityType);
            check(p.getInventory().getItemInOffHand().getAmount()==1,"Horse Feed consumes one from clicked hand "+entityType);horse.remove();
        }
        var horse=(org.bukkit.entity.Horse)p.getWorld().spawnEntity(p.getLocation(),org.bukkit.entity.EntityType.HORSE);horse.setTamed(false);horse.setHealth(1);p.getInventory().setItemInMainHand(feed.asQuantity(2));
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,horse,org.bukkit.inventory.EquipmentSlot.HAND));check(horse.getHealth()==1&&p.getInventory().getItemInMainHand().getAmount()==2,"Untamed horse rejects feed without consuming it");
        horse.setTamed(true);p.setGameMode(GameMode.CREATIVE);Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,horse,org.bukkit.inventory.EquipmentSlot.HAND));check(p.getInventory().getItemInMainHand().getAmount()==2,"Creative Horse Feed is not consumed");horse.remove();p.setGameMode(GameMode.SURVIVAL);
    }
    void feedbackChecks(net.minecraft.server.level.ServerPlayer player,net.minecraft.commands.CommandSourceStack source,List<net.minecraft.network.protocol.Packet<?>> packets)throws ReflectiveOperationException{
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();
        server.getCommands().performPrefixedCommand(source,"loot replace entity @s weapon.mainhand loot cnk:zzz_secret/pan");
        player.getBukkitEntity().getInventory().setItemInOffHand(new ItemStack(Material.BEEF));
        player.getBukkitEntity().getLocation().getBlock().getRelative(BlockFace.DOWN).setType(Material.MAGMA_BLOCK);
        var scoreboard=Bukkit.getScoreboardManager().getMainScoreboard();
        scoreboard.getObjective("ff.pan_done").getScore(player.getScoreboardName()).setScore(0);
        server.getCommands().performPrefixedCommand(source,"function farmstead_feast:pan/held/use");
        check(scoreboard.getObjective("ff.pan_total").getScore(player.getScoreboardName()).getScore()==120,"Actual held session mirrors source cooking duration to player");
        check(scoreboard.getObjective("ff.pan_time").getScore(player.getScoreboardName()).getScore()==0,"Actual held session mirrors initial progress");
        server.getCommands().performPrefixedCommand(source,"function farmstead_feast:pan/held/use");
        check(scoreboard.getObjective("ff.pan_time").getScore(player.getScoreboardName()).getScore()==1,"Actual held continuation mirrors progress");
        packets.clear();server.getCommands().performPrefixedCommand(source,"execute as @e[type=minecraft:marker,tag=ff.pan_session] at @s run function farmstead_feast:pan/held/sizzle");
        check(packets.stream().anyMatch(p->p instanceof net.minecraft.network.protocol.game.ClientboundSoundPacket),"Authoritative held session sends a native sound packet");
        var before=player.getMainHandItem().copy();before.set(net.minecraft.core.component.DataComponents.DAMAGE,42);player.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,before.copy());
        scoreboard.getObjective("ff.pan_time").getScore(player.getScoreboardName()).setScore(50);
        scoreboard.getObjective("ff.pan_total").getScore(player.getScoreboardName()).setScore(100);
        scoreboard.getObjective("ff.pan_done").getScore(player.getScoreboardName()).setScore(0);
        player.startUsingItem(net.minecraft.world.InteractionHand.MAIN_HAND);
        check(player.isUsingItem(),"Probe holds Pan in use");
        var feedback=field(Bukkit.getPluginManager().getPlugin("FarmsteadFeast"),"panFeedback");var tick=feedback.getClass().getDeclaredMethod("tick",org.bukkit.entity.Player.class);tick.setAccessible(true);
        packets.clear();tick.invoke(feedback,player.getBukkitEntity());
        check(packets.stream().anyMatch(p->p instanceof net.minecraft.network.protocol.game.ClientboundSetPlayerInventoryPacket),"Active Pan sends client feedback");
        var visual=packets.stream().filter(p->p instanceof net.minecraft.network.protocol.game.ClientboundSetPlayerInventoryPacket).map(p->(net.minecraft.network.protocol.game.ClientboundSetPlayerInventoryPacket)p).findFirst().orElseThrow();
        check(visual.contents().get(net.minecraft.core.component.DataComponents.CUSTOM_MODEL_DATA).floats().getFirst()==7f,"FD orange bar rounds to thirteen-pixel progress");
        check(net.minecraft.world.item.ItemStack.isSameItemSameComponents(before,player.getMainHandItem()),"Feedback preserves real tool components and durability");
        var flip=feedback.getClass().getDeclaredMethod("flip",io.papermc.paper.event.player.PlayerArmSwingEvent.class);flip.setAccessible(true);flip.invoke(feedback,new io.papermc.paper.event.player.PlayerArmSwingEvent(player.getBukkitEntity(),org.bukkit.inventory.EquipmentSlot.HAND));
        var state=((Map<?,?>)field(feedback,"active")).get(player.getUUID());check((int)field(state,"flip")==Bukkit.getCurrentTick(),"Attack key begins FD twelve-tick wobble");
        player.stopUsingItem();packets.clear();tick.invoke(feedback,player.getBukkitEntity());
        check(packets.stream().anyMatch(p->p instanceof net.minecraft.network.protocol.game.ClientboundSetPlayerInventoryPacket packet&&net.minecraft.world.item.ItemStack.isSameItemSameComponents(before,packet.contents())),"Releasing Pan restores original client item");
    }
    void culinaryChallengeChecks(net.minecraft.server.level.ServerPlayer player){
        var holder=player.level().getServer().getAdvancements().get(net.minecraft.resources.Identifier.parse("farmstead_feast:main/culinary_extravaganza"));
        check(holder!=null,"Culinary Extravaganza loads on the Farmstead Feast tab");
        var progress=player.getAdvancements().getOrStartProgress(holder);check(progress.getProgressText()!=null&&progress.getProgressText().getString().contains("/"),"Challenge exposes native completed/total criteria");
        check(holder.value().criteria().size()>147,"Challenge includes integrated preparations beyond CNK");
    }
    void breweryChecks(net.minecraft.server.level.ServerPlayer player,net.minecraft.commands.CommandSourceStack source){
        var server=player.level().getServer();var p=player.getBukkitEntity();p.getInventory().clear();p.setGameMode(GameMode.SURVIVAL);
        var basin=p.getWorld().spawn(p.getLocation().add(1,0,0),org.bukkit.entity.ItemDisplay.class);player.addTag("cnk.interact_basin");
        java.util.function.Consumer<String> run=cmd->server.getCommands().performPrefixedCommand(source,cmd);
        String id=basin.getUniqueId().toString();
        for(String drink:List.of("apple_cider","beer","blazing_wine","blessing_wine","breezing_wine","chorus_wine","creeping_wine","diving_wine","fine_wine","ginger_beer","gleaming_wine","glow_berry_wine","grape_wine","heroic_wine","mulled_wine","prospecting_wine","sweet_berry_wine")){
            p.getInventory().clear();p.getInventory().setItemInMainHand(new ItemStack(Material.GLASS_BOTTLE,2));
            run.accept("loot replace entity "+id+" contents loot cnk:tools/basin");
            run.accept("data modify entity "+id+" item.components.\"minecraft:custom_data\".cnk.basin set value {callback:\"cnk:drinks/"+drink+"/give\",liquid:\""+drink+"\"}");run.accept("scoreboard players set "+id+" cnk.level 2");
            run.accept("execute as "+id+" at @s run function cnk:basin/empty/main");
            check(p.getInventory().getItemInMainHand().getAmount()==1,"Basin consumes exactly one bottle after delivery "+drink);
            check(Arrays.stream(p.getInventory().getContents()).filter(Objects::nonNull).anyMatch(item->org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item).get(net.minecraft.core.component.DataComponents.CUSTOM_DATA)!=null&&item.getType()!=Material.GLASS_BOTTLE),"Basin delivers actual drink "+drink);
            var delivered=Arrays.stream(p.getInventory().getContents()).filter(Objects::nonNull).filter(item->item.getType()!=Material.GLASS_BOTTLE).findFirst().orElseThrow();net.minecraft.advancements.triggers.CriteriaTriggers.INVENTORY_CHANGED.trigger(player,player.getInventory(),org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(delivered));
            check(p.getAdvancementProgress(Objects.requireNonNull(Bukkit.getAdvancement(new NamespacedKey("farmstead_feast","main/culinary_extravaganza")))).getAwardedCriteria().contains("cnk:"+drink),"Challenge recognizes actual dated brewery output "+drink);

        }
        for(int slot=0;slot<36;slot++)p.getInventory().setItem(slot,new ItemStack(Material.STONE,64));p.getInventory().setItemInMainHand(new ItemStack(Material.GLASS_BOTTLE,2));
        clearDrops(basin.getLocation());run.accept("data modify entity "+id+" item.components.\"minecraft:custom_data\".cnk.basin.callback set value \"cnk:drinks/ginger_beer/give\"");run.accept("scoreboard players set "+id+" cnk.level 2");run.accept("execute as "+id+" at @s run function cnk:basin/empty/main");
        check(p.getInventory().getItemInMainHand().getAmount()==1&&!drops(basin.getLocation()).isEmpty(),"Full inventory spawns drink safely and consumes one bottle");clearDrops(basin.getLocation());
        p.getInventory().clear();p.getInventory().setItemInMainHand(new ItemStack(Material.GLASS_BOTTLE,2));
        run.accept("data modify entity "+id+" item.components.\"minecraft:custom_data\".cnk.basin.callback set value \"farmstead_feast:test_missing_callback\"");run.accept("scoreboard players set "+id+" cnk.level 2");run.accept("execute as "+id+" at @s run function cnk:basin/empty/main");check(p.getInventory().getItemInMainHand().getAmount()==2,"Failed brewing delivery preserves bottles");
        var objective=server.getScoreboard().getObjective("cnk.level");check(server.getScoreboard().getPlayerScoreInfo(net.minecraft.world.scores.ScoreHolder.forNameOnly(id),objective).value()==2,"Failed brewing delivery preserves liquid");
        p.getInventory().clear();p.getInventory().setItemInMainHand(new ItemStack(Material.GLASS_BOTTLE,2));
        run.accept("data modify entity "+id+" item.components.\"minecraft:custom_data\".cnk.basin.callback set value \"cnk:drinks/booze_wine/main\"");run.accept("scoreboard players set "+id+" cnk.level 2");run.accept("execute as "+id+" at @s run function cnk:basin/empty/main");
        check(p.getInventory().getItemInMainHand().getAmount()==1&&p.getWorld().getEntities().stream().anyMatch(entity->entity.getScoreboardTags().contains("cnk.booze_trader")),"Booze Wine retains its source creature callback and consumes one bottle");run.accept("kill @e[tag=cnk.booze_part]");clearDrops(p.getLocation());
        check(p.getAdvancementProgress(Objects.requireNonNull(Bukkit.getAdvancement(new NamespacedKey("farmstead_feast","main/culinary_extravaganza")))).getAwardedCriteria().contains("cnk:booze_wine"),"Successful Booze Wine callback advances the all-recipes challenge");
        basin.remove();player.removeTag("cnk.interact_basin");
        run.accept("loot replace entity @s weapon.mainhand loot cnk:food/blazing_wine");
        run.accept("data modify storage cnk:temp wine_rack.current_item set from entity @s SelectedItem");
        run.accept("execute store result score $age_amount cnk.dummy run compute default integer cnk:time/year_ticks");
        run.accept("data modify storage cnk:temp wine_rack.temp_contents set value []");
        run.accept("function cnk:wine_rack/interact/sprite/age");
        var current=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("wine_rack").getCompoundOrEmpty("current_item");
        var decoded=net.minecraft.world.item.ItemStack.CODEC.parse(player.registryAccess().createSerializationContext(net.minecraft.nbt.NbtOps.INSTANCE),current);
        var elapsed=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("time");
        check(elapsed.getIntOr("year",-1)>=1&&elapsed.getIntOr("day",-1)>=0,"A full-year spirit addition displays positive elapsed age even before world year one");
        check(current.toString().contains("item.cnk.calendar.delta.format.base"),"Spirited wine lore describes elapsed age, not a negative bottling calendar date");
        check(decoded.result().isPresent(),"Spirited wine remains serializable with native ItemStack codec: "+decoded.error()+" "+current);
        check(current.getCompoundOrEmpty("components").getCompoundOrEmpty("minecraft:custom_data").getCompoundOrEmpty("cnk").getCompoundOrEmpty("wine").getBooleanOr("spirited",false),"Spirited flag persists");
        run.accept("function cnk:wine_rack/interact/sprite/age");
        var again=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("wine_rack").getCompoundOrEmpty("current_item");
        check(again.toString().split("item.cnk.wine.spirited",-1).length==2,"Repeated ageing keeps exactly one Spirited lore line");
        var rack=p.getWorld().spawn(p.getLocation().add(1,0,0),org.bukkit.entity.ItemDisplay.class);String rackId=rack.getUniqueId().toString();run.accept("loot replace entity "+rackId+" contents loot cnk:tools/wine_rack");run.accept("data modify entity "+rackId+" item.components.\"minecraft:bundle_contents\" set value []");
        for(int slot=0;slot<4;slot++){
            run.accept("loot replace entity @s weapon.mainhand loot cnk:food/grape_wine");run.accept("data modify storage cnk:temp wine_test set from entity @s SelectedItem");run.accept("data modify storage cnk:temp wine_test.components.\"minecraft:custom_data\".cnk.wine.time set value 0");run.accept("data modify storage cnk:temp wine_test.components.\"minecraft:custom_data\".cnk.wine_rack.slot set value "+slot+"b");run.accept("data modify entity "+rackId+" item.components.\"minecraft:bundle_contents\" append from storage cnk:temp wine_test");
        }
        run.accept("loot replace entity @s weapon.mainhand loot cnk:zzz_secret/spirit_sprite");player.addTag("cnk.interact_wine_rack");run.accept("execute as "+rackId+" at @s run function cnk:wine_rack/interact/sprite/use");player.removeTag("cnk.interact_wine_rack");run.accept("data modify storage cnk:temp rack_after set from entity "+rackId+" item");
        var rackAfter=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("rack_after");var wines=rackAfter.getCompoundOrEmpty("components").getListOrEmpty("minecraft:bundle_contents");check(wines.size()==4,"Spirited rack saves all four wines");
        for(var entry:wines){var wine=((net.minecraft.nbt.CompoundTag)entry).getCompoundOrEmpty("components").getCompoundOrEmpty("minecraft:custom_data").getCompoundOrEmpty("cnk").getCompoundOrEmpty("wine");check(wine.getBooleanOr("spirited",false)&&wine.getIntOr("time",0)==-server.getScoreboard().getPlayerScoreInfo(net.minecraft.world.scores.ScoreHolder.forNameOnly("$age_amount"),server.getScoreboard().getObjective("cnk.dummy")).value(),"Actual rack interaction persists Spirited flag and backdated age for each bottle");}
        check(net.minecraft.world.item.ItemStack.CODEC.parse(player.registryAccess().createSerializationContext(net.minecraft.nbt.NbtOps.INSTANCE),rackAfter).result().isPresent(),"Full Spirited rack remains serializable");rack.remove();p.getInventory().clear();
    }
    void reportedRegressionChecks(net.minecraft.server.level.ServerPlayer actor,net.minecraft.commands.CommandSourceStack source)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var blocks=field(plugin,"crates");var visuals=field(plugin,"cropVisuals");var world=actor.getBukkitEntity().getWorld();var player=actor.getBukkitEntity();
        var quiet=Class.forName("io.farmsteadfeast.RecipeBookVisuals",true,plugin.getClass().getClassLoader()).getDeclaredMethod("quietAdvancements",net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket.class,Set.class);quiet.setAccessible(true);var cached=new HashSet<net.minecraft.resources.Identifier>();var seed=net.minecraft.resources.Identifier.parse("cnk:seed");
        var holder=actor.level().getServer().getAdvancements().get(seed);var added=new net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket(false,List.of(new net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket.PositionedAdvancement(holder,0,0)),Set.of(),Map.of(),true);
        check(quiet.invoke(null,added,cached)!=null&&quiet.invoke(null,added,cached)==null,"Internal seed definition is sent once and repeated adds produce no client tree update");
        var removed=new net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket(false,List.of(),Set.of(seed,net.minecraft.resources.Identifier.parse("cnk:cooldown")),Map.of(),true);check(quiet.invoke(null,removed,cached)==null,"Seed cooldown removals never churn the client advancement tree");
        var visible=net.minecraft.resources.Identifier.parse("minecraft:story/root");var mixed=new net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket(false,List.of(),Set.of(seed,visible),Map.of(seed,new net.minecraft.advancements.AdvancementProgress(),visible,new net.minecraft.advancements.AdvancementProgress()),false);var filtered=(net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket)quiet.invoke(null,mixed,cached);
        check(filtered.removed().equals(Set.of(visible))&&filtered.progress().keySet().equals(Set.of(visible))&&!filtered.showAdvancements(),"Real advancement removals, progress and packet flags survive internal churn filtering");
        var reset=new net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket(true,added.added(),Set.of(),Map.of(),true);check(((net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket)quiet.invoke(null,reset,cached)).added().size()==1,"Advancement reset resends the internal definition after clearing its cache");
        var quietChat=Class.forName("io.farmsteadfeast.RecipeBookVisuals",true,plugin.getClass().getClassLoader()).getDeclaredMethod("quietFeedback",net.minecraft.network.chat.Component.class);quietChat.setAccessible(true);
        for(String key:List.of("commands.trigger.set.success","commands.trigger.add.success","commands.trigger.simple.success","commands.function.success.single","commands.function.result")){
            var detail=net.minecraft.network.chat.Component.translatable(key,net.minecraft.network.chat.Component.literal("cnk:settings"),3);
            check((boolean)quietChat.invoke(null,detail),"Internal success feedback hidden "+key);
            check((boolean)quietChat.invoke(null,net.minecraft.network.chat.Component.translatable("chat.type.admin","Item Display",detail)),"Nested admin success feedback hidden "+key);
        }
        check(!(boolean)quietChat.invoke(null,net.minecraft.network.chat.Component.translatable("commands.trigger.set.success","my_objective",3)),"Unrelated trigger success stays visible");
        check(!(boolean)quietChat.invoke(null,net.minecraft.network.chat.Component.translatable("commands.function.unknown","cnk:missing")),"Function errors stay visible");
        check(!(boolean)quietChat.invoke(null,net.minecraft.network.chat.Component.literal("cnk:settings is mentioned in ordinary chat")),"Ordinary text stays visible");
        var commandSource=net.minecraft.commands.CommandSourceStack.class.getDeclaredField("source");commandSource.setAccessible(true);var commandSeen=new java.util.concurrent.atomic.AtomicBoolean();
        actor.level().getServer().getCommands().getDispatcher().register(net.minecraft.commands.Commands.literal("ff_quiet_probe").executes(context->{try{var output=(net.minecraft.commands.CommandSource)commandSource.get(context.getSource());check(!output.acceptsSuccess()&&!output.shouldInformAdmins()&&output.acceptsFailure(),"Automated commands suppress feedback/admin broadcasts while retaining error output");commandSeen.set(true);context.getSource().sendSuccess(()->net.minecraft.network.chat.Component.literal("FF_SHOULD_BE_SILENT"),true);return 1;}catch(IllegalAccessException failure){throw new IllegalStateException(failure);}}));
        var run=Class.forName("io.farmsteadfeast.QuietCommands",true,plugin.getClass().getClassLoader()).getDeclaredMethod("run",String.class);run.setAccessible(true);run.invoke(null,"ff_quiet_probe");check(commandSeen.get(),"Quiet command bridge executes through the actual native dispatcher");
        var prototype=plugin.getClass().getDeclaredMethod("item",String.class);prototype.setAccessible(true);
        var sounds=Class.forName("io.farmsteadfeast.BlockSounds",true,plugin.getClass().getClassLoader()).getDeclaredMethod("sound",String.class);sounds.setAccessible(true);
        check(sounds.invoke(null,"farmstead_feast:bamboo_basket")==net.minecraft.world.level.block.SoundType.BAMBOO_WOOD&&sounds.invoke(null,"farmstead_feast:camp_oven")==net.minecraft.world.level.block.SoundType.LANTERN&&sounds.invoke(null,"farmstead_feast:canvas_rug")==net.minecraft.world.level.block.SoundType.GRASS&&sounds.invoke(null,"farmstead_feast:full_tatami_mat")==net.minecraft.world.level.block.SoundType.WOOL&&sounds.invoke(null,"minecraft:stone")==null,"Custom block sounds follow FD source materials and preserve ordinary vanilla blocks");
        var create=blocks.getClass().getDeclaredMethod("create",Block.class,String.class,ItemStack.class,BlockFace.class,boolean.class);create.setAccessible(true);
        var masked=visuals.getClass().getDeclaredMethod("masked",UUID.class,net.minecraft.core.BlockPos.class);masked.setAccessible(true);
        var baskets=field(plugin,"baskets");var render=baskets.getClass().getDeclaredMethod("render",org.bukkit.entity.ItemDisplay.class);render.setAccessible(true);
        var block=world.getBlockAt(8,135,8);var previousBlock=block.getState();var previousFloor=block.getRelative(BlockFace.DOWN).getState();block.getRelative(BlockFace.DOWN).setType(Material.STONE,false);
        for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
            var display=(org.bukkit.entity.ItemDisplay)create.invoke(blocks,block,"bamboo_basket",prototype.invoke(plugin,"farmstead_feast:bamboo_basket"),BlockFace.UP,false);
            display.getPersistentDataContainer().set(new NamespacedKey(plugin,"basket_face"),org.bukkit.persistence.PersistentDataType.STRING,face.name());render.invoke(baskets,display);
            check(display.getPersistentDataContainer().get(new NamespacedKey(plugin,"basket_face"),org.bukkit.persistence.PersistentDataType.STRING).equals("UP"),"Every saved basket orientation migrates upright without replacing storage "+face);
            check(display.getLocation().toVector().distance(block.getLocation().add(.5,.5,.5).toVector())<.001&&display.getTransformation().getTranslation().lengthSquared()==0,"Basket rotates around the block center without a half-block offset "+face);
            var packet=(net.minecraft.network.protocol.game.ClientboundBlockUpdatePacket)masked.invoke(visuals,world.getUID(),new net.minecraft.core.BlockPos(8,135,8));check(packet.getBlockState().is(net.minecraft.world.level.block.Blocks.BARRIER),"Basket sends solid invisible client collision rather than air "+face);
        }
        var ropes=field(plugin,"ropes");var connections=ropes.getClass().getDeclaredMethod("connections",Block.class,boolean.class,BlockFace.class,BlockFace.class);connections.setAccessible(true);
        var model=ropes.getClass().getDeclaredMethod("model",org.bukkit.entity.ItemDisplay.class,JsonObject.class);model.setAccessible(true);
        var orientation=world.spawn(block.getLocation(),org.bukkit.entity.ItemDisplay.class);orientation.setItemStack(new ItemStack(Material.BARRIER));
        for(int angle:new int[]{0,90,180,270}){
            var spec=new JsonObject();spec.addProperty("model","farmstead_feast:block/rope_fence_side");spec.addProperty("y",angle);model.invoke(ropes,orientation,spec);
            var actual=new org.joml.Vector3f(0,0,-1).rotateY((float)Math.toRadians(180-orientation.getYaw()));var expected=new org.joml.Vector3f(0,0,-1).rotateY((float)Math.toRadians(-angle));
            check(actual.distance(expected)<.001,"Rendered fence arm follows its world connection on both axes "+angle);
        }orientation.remove();
        var board=world.spawn(block.getLocation(),org.bukkit.entity.ItemDisplay.class);var shown=world.spawn(block.getLocation(),org.bukkit.entity.ItemDisplay.class);
        shown.setTransformation(new org.bukkit.util.Transformation(new org.joml.Vector3f(),new org.joml.Quaternionf(0,.5f,0,1),new org.joml.Vector3f(.55f),new org.joml.Quaternionf(-1,0,0,1)));
        var boardClass=Class.forName("io.farmsteadfeast.BoardContainer",true,plugin.getClass().getClassLoader());var constructor=boardClass.getDeclaredConstructors()[0];constructor.setAccessible(true);var endpoint=constructor.newInstance(board,field(plugin,"comparators"));var appearance=boardClass.getDeclaredMethod("appearance",org.bukkit.entity.ItemDisplay.class);appearance.setAccessible(true);appearance.invoke(endpoint,shown);
        var storedMethod=boardClass.getDeclaredMethod("stored");storedMethod.setAccessible(true);
        check(storedMethod.invoke(endpoint)==null,"Empty board has no stored ingredient");
        var decoration=world.spawn(block.getLocation(),org.bukkit.entity.ItemDisplay.class);var hitbox=world.spawn(block.getLocation(),org.bukkit.entity.Interaction.class);
        hitbox.addScoreboardTag("cnk.cutting_board_item");board.addPassenger(decoration);board.addPassenger(hitbox);shown.addScoreboardTag("cnk.cutting_board_item");board.addPassenger(shown);
        check(storedMethod.invoke(endpoint)==shown,"Board finds its tagged ingredient after unrelated display and interaction passengers");
        shown.removeScoreboardTag("cnk.cutting_board_item");check(storedMethod.invoke(endpoint)==null,"Board does not treat an untagged display as stored food");
        decoration.remove();hitbox.remove();
        check(shown.getItemDisplayTransform()==org.bukkit.entity.ItemDisplay.ItemDisplayTransform.FIXED&&Math.abs(shown.getTransformation().getLeftRotation().lengthSquared()-1)<.001&&Math.abs(shown.getTransformation().getRightRotation().lengthSquared()-1)<.001,"Legacy board items retain source scale with unit rotations and fixed item pose");
        clearDrops(block.getLocation());shown.addScoreboardTag("cnk.cutting_board_item");shown.addScoreboardTag("farmstead_feast.board_stack");shown.setItemStack(new ItemStack(Material.OAK_LOG,5));board.addPassenger(shown);check(((net.minecraft.world.Container)endpoint).getItem(0).getCount()==1&&drops(block.getLocation()).stream().filter(e->e.getItemStack().getType()==Material.OAK_LOG).mapToInt(e->e.getItemStack().getAmount()).sum()==4,"Legacy physical stack retains one board item and returns every surplus item once");((net.minecraft.world.Container)endpoint).getItem(0);check(drops(block.getLocation()).stream().mapToInt(e->e.getItemStack().getAmount()).sum()==4,"Repeated board sync cannot duplicate the migrated surplus");clearDrops(block.getLocation());shown.remove();board.remove();
        for(String name:List.of("rope_fence","rope_fence_gate","safety_net")){
            create.invoke(blocks,block,name,prototype.invoke(plugin,"farmstead_feast:"+name),BlockFace.UP,false);connections.invoke(ropes,block,true,BlockFace.UP,null);
            if(!name.equals("safety_net")){
                var displayMethod=blocks.getClass().getDeclaredMethod("display",Block.class);displayMethod.setAccessible(true);var root=(org.bukkit.entity.ItemDisplay)displayMethod.invoke(blocks,block);var target=root.getPassengers().stream().filter(e->e instanceof org.bukkit.entity.Interaction).map(e->(org.bukkit.entity.Interaction)e).findFirst().orElseThrow();
                check(Math.abs(target.getLocation().getY()-block.getY())<.001&&target.getInteractionHeight()>=1.5&&target.getInteractionWidth()>1,"Fence target spans lower and upper collision and precedes invisible block picking "+name);
                var hit=ropes.getClass().getDeclaredMethod("hit",Block.class,org.bukkit.entity.Player.class);hit.setAccessible(true);var previous=player.getLocation();
                for(double height:new double[]{.15,.85,1.35}){player.teleport(block.getLocation().add(.05,height-player.getEyeHeight(),-2));actor.setYRot(0);actor.setXRot(0);check(hit.invoke(ropes,block,player)!=null,"Fence accepts edge hits throughout the full target height "+name+" "+height);}player.teleport(previous);
            }
            var pos=new net.minecraft.core.BlockPos(8,135,8);var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var packet=(net.minecraft.network.protocol.game.ClientboundBlockUpdatePacket)masked.invoke(visuals,world.getUID(),pos);
            var client=packet.getBlockState().getCollisionShape(level,pos);var upper=(net.minecraft.network.protocol.game.ClientboundBlockUpdatePacket)masked.invoke(visuals,world.getUID(),pos.above());client=net.minecraft.world.phys.shapes.Shapes.or(client,upper.getBlockState().getCollisionShape(level,pos.above()).move(0,1,0));
            check(!net.minecraft.world.phys.shapes.Shapes.joinIsNotEmpty(level.getBlockState(pos).getCollisionShape(level,pos),client,net.minecraft.world.phys.shapes.BooleanOp.ONLY_FIRST),"Client collision envelope contains every server collision surface "+name);
            if(name.equals("safety_net")){
                check(packet.getBlockState().is(net.minecraft.world.level.block.Blocks.PETRIFIED_OAK_SLAB),"Safety Net uses a hidden horizontal half-slab collider");
                var displayMethod=blocks.getClass().getDeclaredMethod("display",Block.class);displayMethod.setAccessible(true);var root=(org.bukkit.entity.ItemDisplay)displayMethod.invoke(blocks,block);
                check(root.getPassengers().stream().anyMatch(e->e instanceof org.bukkit.entity.BlockDisplay floor&&floor.getBlock().getMaterial()==Material.STONE&&Math.abs(floor.getTransformation().getTranslation().y+23/16f)<.001),"Net restores the exact supporting floor geometry hidden by slab occlusion");
            }
        }
        var forget=blocks.getClass().getDeclaredMethod("forget",Block.class);forget.setAccessible(true);forget.invoke(blocks,block);previousBlock.update(true,false);previousFloor.update(true,false);
        var scoreboard=Bukkit.getScoreboardManager().getMainScoreboard();int uid=scoreboard.getObjective("cnk.uid").getScore(player.getName()).getScore();
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/database/set/main {flag:\"item.minecraft.kelp\"}");
        server.getCommands().performPrefixedCommand(source,"data remove storage cnk:cookbook database."+server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("database").getStringOr("key","")+".\"block.minecraft.kelp\"");server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/database/get/main");
        check(server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("database").getCompoundOrEmpty("player_data").getBooleanOr("block.minecraft.kelp",false),"Existing kelp discovery migrates to the block localization key before page resolution");
    }

    void performanceChecks(org.bukkit.plugin.Plugin plugin,Object ovens,Object oven,net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        boolean baseline="true".equals(System.getenv("FSF_PERF_BASELINE"));
        var visuals=field(plugin,"cropVisuals");var added=visuals.getClass().getDeclaredMethod("added",com.destroystokyo.paper.event.entity.EntityAddToWorldEvent.class);added.setAccessible(true);
        long before=Bukkit.getScheduler().getPendingTasks().stream().filter(t->t.getOwner()==plugin).count();
        for(int i=0;i<100;i++)added.invoke(visuals,new com.destroystokyo.paper.event.entity.EntityAddToWorldEvent(player.getBukkitEntity(),player.getBukkitEntity().getWorld()));
        long deferred=Bukkit.getScheduler().getPendingTasks().stream().filter(t->t.getOwner()==plugin).count()-before;
        check(deferred==(baseline?100:0),"Crop masking defers only supported display entity types");
        var recipesField=ovens.getClass().getDeclaredField("recipes");recipesField.setAccessible(true);var original=(List<?>)recipesField.get(ovens);long[] visits={0};
        for(Object recipe:original){var groups=recipe.getClass().getDeclaredMethod("groups");groups.setAccessible(true);check(!((List<?>)groups.invoke(recipe)).isEmpty(),"Shipped station recipes require ingredient inputs");}
        var counting=new AbstractList<Object>(){public int size(){return original.size();}public Object get(int i){visits[0]++;return original.get(i);}};
        var tick=ovens.getClass().getDeclaredMethod("tick",oven.getClass());tick.setAccessible(true);int clock=(int)field(ovens,"clock");setField(ovens,"clock",1);recipesField.set(ovens,counting);
        var times=new JsonArray();long measuredVisits;
        try{
            for(int i=0;i<100;i++)tick.invoke(ovens,oven);visits[0]=0;
            for(int sample=0;sample<3;sample++){long start=System.nanoTime();for(int i=0;i<1000;i++)tick.invoke(ovens,oven);times.add(System.nanoTime()-start);}
            measuredVisits=visits[0];check(measuredVisits==(baseline?3000L*original.size():0),"Empty station does not visit impossible recipe candidates");
            check(field(oven,"meal")==null&&(int)field(oven,"progress")==0,"Empty heated station keeps empty buffer and zero progress");
        }finally{recipesField.set(ovens,original);setField(ovens,"clock",clock);}
        var result=new JsonObject();result.addProperty("baseline",baseline);result.addProperty("station_recipes",original.size());result.addProperty("idle_ticks",3000);result.addProperty("recipe_visits",measuredVisits);result.add("elapsed_ns_per_1000_idle_ticks",times);result.addProperty("unrelated_entity_events",100);result.addProperty("deferred_crop_tasks",deferred);result.addProperty("timing_limit","Synthetic same-thread isolated fixture; no server-wide TPS claim.");
        var signal=ovens.getClass().getDeclaredMethod("signal",oven.getClass());signal.setAccessible(true);var block=(Block)field(oven,"block");var key=new NamespacedKey(plugin,"camp_oven_state");
        var savedState=((Skull)block.getState()).getPersistentDataContainer().get(key,org.bukkit.persistence.PersistentDataType.STRING);
        for(int i=0;i<200;i++)signal.invoke(ovens,oven);
        var signalTimes=new JsonArray();
        for(int sample=0;sample<5;sample++){long start=System.nanoTime();for(int i=0;i<1000;i++)signal.invoke(ovens,oven);signalTimes.add(System.nanoTime()-start);}
        check(Objects.equals(savedState,((Skull)block.getState()).getPersistentDataContainer().get(key,org.bukkit.persistence.PersistentDataType.STRING)),"Repeated comparator updates preserve the exact saved Camp Oven state");
        result.add("elapsed_ns_per_1000_comparator_updates",signalTimes);
        try{java.nio.file.Files.writeString(java.nio.file.Path.of("performance-probe.json"),result.toString(),StandardCharsets.UTF_8);}catch(IOException error){throw new UncheckedIOException(error);}
    }

    void ovenChecks(net.minecraft.server.level.ServerPlayer player,List<net.minecraft.network.protocol.Packet<?>> packets)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var ovens=field(plugin,"ovens");var world=Bukkit.getWorlds().getFirst();var block=world.getBlockAt(25,85,25);var below=block.getRelative(BlockFace.DOWN);below.setType(Material.CAMPFIRE);block.setType(Material.PLAYER_HEAD);
        var itemMethod=plugin.getClass().getDeclaredMethod("item",String.class);itemMethod.setAccessible(true);var item=(ItemStack)itemMethod.invoke(plugin,"farmstead_feast:camp_oven");
        var event=new org.bukkit.event.block.BlockPlaceEvent(block,block.getState(),below,item,player.getBukkitEntity(),true,org.bukkit.inventory.EquipmentSlot.HAND);
        Bukkit.getPluginManager().callEvent(event);
        var loaded=(Map<?,?>)field(ovens,"loaded");var oven=loaded.values().stream().filter(o->{try{return field(o,"block").equals(block);}catch(Exception error){throw new RuntimeException(error);}}).findFirst().orElseThrow();
        check(player.getBukkitEntity().getAdvancementProgress(Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/place_cooking_pot"))).isDone(),"Placed Camp Oven completes source cooking-pot milestone");
        var inventory=((InventoryHolder)oven).getInventory();
        check(inventory.getSize()==27,"Camp Oven keeps vanilla slot container");
        performanceChecks(plugin,ovens,oven,player);
        check(inventory.getItem(0).getItemMeta().isHideTooltip(),"Unused Camp Oven slots suppress the entire tooltip");
        var display=world.getEntity((UUID)field(oven,"display"));
        var nativeItem=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(((org.bukkit.entity.ItemDisplay)display).getItemStack());
        check(nativeItem.get(net.minecraft.core.component.DataComponents.CUSTOM_MODEL_DATA).flags().equals(List.of(true)),"FD tray appears over campfire");
        var open=ovens.getClass().getDeclaredMethod("open",oven.getClass(),org.bukkit.entity.Player.class,org.bukkit.inventory.EquipmentSlot.class);open.setAccessible(true);
        player.getBukkitEntity().getInventory().setItemInMainHand(null);packets.clear();open.invoke(ovens,oven,player.getBukkitEntity(),org.bukkit.inventory.EquipmentSlot.HAND);
        check(packets.stream().anyMatch(p->p instanceof net.minecraft.network.protocol.game.ClientboundOpenScreenPacket packet&&io.papermc.paper.adventure.PaperAdventure.asAdventure(packet.getTitle()).toString().contains("camp_oven_gui")),"Camp Oven opens original FD artwork title font packets="+packets.stream().map(p->p instanceof net.minecraft.network.protocol.game.ClientboundOpenScreenPacket packet?packet.getTitle().toString():p.getClass().getSimpleName()).toList());
        player.getBukkitEntity().closeInventory();
        JsonObject recipe;
        try(var in=((JavaPlugin)plugin).getResource("recipes.json");var reader=new InputStreamReader(in,StandardCharsets.UTF_8)){
            recipe=JsonParser.parseReader(reader).getAsJsonObject().getAsJsonArray("camp_oven").asList().stream().map(JsonElement::getAsJsonObject)
                .filter(r->r.get("distinct_slots").getAsBoolean()&&r.get("serving_container").getAsString().equals("minecraft:bowl")).findFirst().orElseThrow();
        }catch(IOException error){throw new UncheckedIOException(error);}
        int[] inputs={1,2,3,10,11,12};int n=0;
        for(var group:recipe.getAsJsonArray("ingredient_groups"))inventory.setItem(inputs[n++],((ItemStack)itemMethod.invoke(plugin,group.getAsJsonArray().get(0).getAsString())).asOne());
        var tick=ovens.getClass().getDeclaredMethod("tick",oven.getClass());tick.setAccessible(true);
        int duration=recipe.get("cooking_ticks").getAsInt(),yield=recipe.get("quantity").getAsInt();
        for(int i=0;i<duration;i++)tick.invoke(ovens,oven);
        check(field(oven,"meal") instanceof ItemStack meal&&meal.getAmount()==yield,"Camp Oven cooks exact FD yield into meal buffer");
        for(boolean includeData:new boolean[]{false,true}){
            player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);player.getBukkitEntity().getInventory().clear();var pick=new io.papermc.paper.event.player.PlayerPickBlockEvent(player.getBukkitEntity(),block,new ItemStack(Material.PLAYER_HEAD),includeData,0,-1);Bukkit.getPluginManager().callEvent(pick);var copied=player.getBukkitEntity().getInventory().getItemInMainHand();
            var bytes=copied.getPersistentDataContainer().get(new NamespacedKey(plugin,"camp_oven_meal"),org.bukkit.persistence.PersistentDataType.BYTE_ARRAY);check(pick.isCancelled()&&bytes!=null&&ItemStack.deserializeBytes(bytes).getAmount()==yield&&((ItemStack)field(oven,"meal")).getAmount()==yield,"Camp Oven pick includes stored meals without removing them "+includeData);
        }
        player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.getBukkitEntity().getInventory().clear();
        check(inventory.getItem(25)==null,"Meal waits for serving container");
        for(int slot:inputs)check(inventory.getItem(slot)==null,"FD input consumed once at completion");
        inventory.setItem(23,new ItemStack(Material.BOWL,yield));tick.invoke(ovens,oven);
        check(inventory.getItem(25)!=null&&inventory.getItem(25).getAmount()==yield,"Bowl serves original recipe yield");
        check(inventory.getItem(23)==null&&field(oven,"meal")==null,"Serving consumes matching containers and buffer exactly");
        var save=ovens.getClass().getDeclaredMethod("save",oven.getClass());save.setAccessible(true);save.invoke(ovens,oven);
        var unchangedChunk=((org.bukkit.craftbukkit.CraftWorld)block.getWorld()).getHandle().getChunkAt(new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ()));unchangedChunk.tryMarkSaved();
        long idleSaveStart=System.nanoTime();for(int unchanged=0;unchanged<100;unchanged++)save.invoke(ovens,oven);
        getLogger().info("FF_IDLE_OVEN_SAVE_100_NS "+(System.nanoTime()-idleSaveStart));check(!unchangedChunk.isUnsaved(),"Unchanged oven saves do not serialize and dirty the chunk repeatedly");
        player.getBukkitEntity().closeInventory();player.setShiftKeyDown(true);player.getBukkitEntity().getInventory().setItemInMainHand(null);
        denyInteraction=true;try{Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(player.getBukkitEntity(),org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,null,block,BlockFace.UP,EquipmentSlot.HAND));}finally{denyInteraction=false;}
        check(!(boolean)field(oven,"handle"),"Interaction protection prevents handle changes");
        open.invoke(ovens,oven,player.getBukkitEntity(),EquipmentSlot.HAND);player.setShiftKeyDown(false);
        check((boolean)field(oven,"handle")&&org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(((org.bukkit.entity.ItemDisplay)display).getItemStack()).get(net.minecraft.core.component.DataComponents.CUSTOM_MODEL_DATA).flags().equals(List.of(false,true)),"Empty-hand sneak-use raises source handle instead of opening GUI or showing tray");
        check(((Map<?,?>)field(oven,"usedRecipes")).get(recipe.get("source_recipe").getAsString()).equals(1),"Cooking records the completed source recipe count");
        ((net.minecraft.world.entity.Entity)field(oven,"endpoint")).discard();((Map<?,?>)loaded).clear();var load=ovens.getClass().getDeclaredMethod("load",Chunk.class);load.setAccessible(true);load.invoke(ovens,block.getChunk());
        oven=loaded.values().stream().filter(o->{try{return field(o,"block").equals(block);}catch(Exception error){throw new RuntimeException(error);}}).findFirst().orElseThrow();
        check(((InventoryHolder)oven).getInventory().getItem(25).getAmount()==yield,"Saved Camp Oven reload preserves served stack");
        check((boolean)field(oven,"handle"),"Camp Oven handle persists through reload");player.setShiftKeyDown(true);open.invoke(ovens,oven,player.getBukkitEntity(),EquipmentSlot.HAND);player.setShiftKeyDown(false);check(!(boolean)field(oven,"handle"),"Second sneak-use lowers handle");
        check(((Map<?,?>)field(oven,"usedRecipes")).get(recipe.get("source_recipe").getAsString()).equals(1),"Reload preserves per-recipe cooking XP counts");
        ovenRecipeChecks(ovens,oven,plugin,itemMethod);
        ovenAutomationChecks(oven,block);
        var roll=ovens.getClass().getDeclaredMethod("experience",double.class);roll.setAccessible(true);int fraction=0;
        for(int attempt=0;attempt<1024;attempt++){int value=(int)roll.invoke(null,.4);check(value==0||value==1,"Cooking fractional XP stays within source bounds");fraction+=value;}
        check(fraction>0&&fraction<1024,"Cooking fractional XP is probabilistically retained");
        check((int)roll.invoke(null,0d)==0&&(int)roll.invoke(null,100d)==100,"Cooking integer XP is exact");
        ((Map<?,?>)field(oven,"usedRecipes")).clear();setField(oven,"xp",100d);
        for(var entity:world.getNearbyEntities(player.getBukkitEntity().getLocation(),3,3,3))if(entity instanceof org.bukkit.entity.ExperienceOrb)entity.remove();
        var effects=ovens.getClass().getDeclaredMethod("effects",oven.getClass(),org.bukkit.entity.Player.class);effects.setAccessible(true);effects.invoke(ovens,oven,player.getBukkitEntity());
        check(world.getNearbyEntities(player.getBukkitEntity().getLocation(),3,3,3).stream().filter(e->e instanceof org.bukkit.entity.ExperienceOrb).mapToInt(e->((org.bukkit.entity.ExperienceOrb)e).getExperience()*((org.bukkit.craftbukkit.entity.CraftExperienceOrb)e).getHandle().count).sum()==100,"Legacy oven XP becomes real native orbs for Mending and pickup events");
        check((double)field(oven,"xp")==0&&((Map<?,?>)field(oven,"usedRecipes")).isEmpty(),"Claiming clears cooking XP exactly once");
        below.setType(Material.STONE);var entities=ovens.getClass().getDeclaredMethod("entities",oven.getClass());entities.setAccessible(true);entities.invoke(ovens,oven);
        nativeItem=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(((org.bukkit.entity.ItemDisplay)display).getItemStack());
        check(nativeItem.get(net.minecraft.core.component.DataComponents.CUSTOM_MODEL_DATA).flags().equals(List.of(false)),"FD tray disappears over solid support");
        var portableMeal=(ItemStack)itemMethod.invoke(plugin,"farmstead_feast:cooked_rice");setField(oven,"meal",portableMeal.asQuantity(3));setField(oven,"container","minecraft:bowl");
        clearDrops(block.getLocation());player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        check(player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ())),"Native player breaks the Camp Oven");
        var dropped=drops(block.getLocation()).stream().filter(e->e.getItemStack().getType()==Material.PLAYER_HEAD).toList();
        check(dropped.size()==1,"Breaking Camp Oven drops exactly one pot carrier");
        var recovered=dropped.getFirst().getItemStack();var recoveredNative=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(recovered);
        check(recoveredNative.get(net.minecraft.core.component.DataComponents.CUSTOM_MODEL_DATA).floats().getFirst()==1f,"Portable three-serving oven has source one-pixel fill bar");
        check(recoveredNative.get(net.minecraft.core.component.DataComponents.CONTAINER).nonEmptyItemCopyStream().mapToInt(net.minecraft.world.item.ItemStack::getCount).sum()==3,"Native tooltip preview shows actual stored meal count");
        check(recoveredNative.get(net.minecraft.core.component.DataComponents.ITEM_NAME).equals(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item).get(net.minecraft.core.component.DataComponents.ITEM_NAME)),"Native break preserves Camp Oven item name: "+recoveredNative.getHoverName().getString());
        check(recoveredNative.get(net.minecraft.core.component.DataComponents.PROFILE).equals(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item).get(net.minecraft.core.component.DataComponents.PROFILE)),"Break/drop metadata preserves the exact texture profile without an empty head owner");
        var serving=Bukkit.craftItemResult(new ItemStack[]{recovered,new ItemStack(Material.BOWL),null,null,null,null,null,null,null},world);
        check(serving.getResult().isSimilar(portableMeal)&&serving.getResult().getAmount()==1,"Actual broken oven meal can be served through native crafting");

    }
    void setField(Object target,String name,Object value)throws ReflectiveOperationException{var f=target.getClass().getDeclaredField(name);f.setAccessible(true);f.set(target,value);}
    void foodServingChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var manager=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer().getRecipeManager();
        var key=net.minecraft.resources.ResourceKey.<net.minecraft.world.item.crafting.Recipe<?>>create(net.minecraft.core.registries.Registries.RECIPE,net.minecraft.resources.Identifier.parse("farmstead_feast:food_serving"));
        var recipe=(net.minecraft.world.item.crafting.CraftingRecipe)manager.byKey(key).orElseThrow().value();
        check(recipe.isSpecial()&&recipe.display().isEmpty()&&recipe.placementInfo().isImpossibleToPlace(),"Portable serving remains an always-known special recipe without static book entries");
        var mealKey=new NamespacedKey(plugin,"camp_oven_meal");var containerKey=new NamespacedKey(plugin,"camp_oven_container");var keepKey=new NamespacedKey("serving_test","keep");
        var pot=(ItemStack)get.invoke(plugin,"farmstead_feast:camp_oven");check(pot.getMaxStackSize()==1,"New Camp Ovens retain FD's unstackable item behavior");
        pot.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Travel Kitchen"));
        var meal=(ItemStack)get.invoke(plugin,"farmstead_feast:cooked_rice");meal.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Packed Lunch"));meal.editPersistentDataContainer(data->data.set(keepKey,org.bukkit.persistence.PersistentDataType.INTEGER,42));
        pot.editPersistentDataContainer(data->{data.set(mealKey,org.bukkit.persistence.PersistentDataType.BYTE_ARRAY,meal.asQuantity(3).serializeAsBytes());data.set(containerKey,org.bukkit.persistence.PersistentDataType.STRING,"BOWL");data.set(keepKey,org.bukkit.persistence.PersistentDataType.INTEGER,73);});
        var customPot=pot.clone();customPot.editPersistentDataContainer(data->data.set(containerKey,org.bukkit.persistence.PersistentDataType.STRING,"farmstead_feast:half_dragon_egg_shell"));
        var customGrid=net.minecraft.core.NonNullList.withSize(4,net.minecraft.world.item.ItemStack.EMPTY);customGrid.set(0,org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(customPot));customGrid.set(1,org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy((ItemStack)get.invoke(plugin,"farmstead_feast:half_dragon_egg_shell")));
        var customInput=net.minecraft.world.item.crafting.CraftingInput.of(2,2,customGrid);check(recipe.matches(customInput,player.level())&&org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(recipe.assemble(customInput)).isSimilar(meal),"Portable pot serves with canonical custom Dragon Egg Shell");
        customGrid.set(1,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.POISONOUS_POTATO));check(!recipe.matches(net.minecraft.world.item.crafting.CraftingInput.of(2,2,customGrid),player.level()),"Portable custom container rejects ordinary carrier lookalikes");
        var original=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(pot);
        for(int width:new int[]{2,3})for(int slot:new int[]{0,width*width-1}){
            var grid=net.minecraft.core.NonNullList.withSize(width*width,net.minecraft.world.item.ItemStack.EMPTY);grid.set(slot,original.copy());grid.set(slot==0?1:0,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL,4));
            var input=net.minecraft.world.item.crafting.CraftingInput.of(width,width,grid);var chosen=manager.getRecipeFor(net.minecraft.world.item.crafting.RecipeType.CRAFTING,input,player.level());
            check(chosen.isPresent()&&chosen.get().id().equals(key),"Native manager selects portable serving at either grid corner "+width+"/"+slot);
            check(org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(recipe.assemble(input)).equals(meal.asOne()),"Serving preserves all saved meal components "+width+"/"+slot);
            var leftovers=recipe.getRemainingItems(input);var returned=org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(leftovers.get(slot));
            check(ItemStack.deserializeBytes(returned.getPersistentDataContainer().get(mealKey,org.bukkit.persistence.PersistentDataType.BYTE_ARRAY)).getAmount()==2,"Serving returns two remaining meals "+width+"/"+slot);
            check(leftovers.get(slot).get(net.minecraft.core.component.DataComponents.CONTAINER).nonEmptyItemCopyStream().mapToInt(net.minecraft.world.item.ItemStack::getCount).sum()==2,"Portable serving refreshes tooltip meal count immediately");
            returned.editPersistentDataContainer(data->data.set(mealKey,org.bukkit.persistence.PersistentDataType.BYTE_ARRAY,meal.asQuantity(3).serializeAsBytes()));
            returned.unsetData(io.papermc.paper.datacomponent.DataComponentTypes.CONTAINER);returned.unsetData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_MODEL_DATA);
            check(returned.equals(pot)&&net.minecraft.world.item.ItemStack.matches(input.getItem(slot),original),"Preview/remainder preserve original input, name, profile and unrelated PDC "+width+"/"+slot);
            grid.set(slot==0?1:0,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.GLASS_BOTTLE));check(!recipe.matches(net.minecraft.world.item.crafting.CraftingInput.of(width,width,grid),player.level()),"Wrong serving container is rejected");
        }
        for(int scenario=0;scenario<5;scenario++){
            var invalid=scenario<3?pot.asOne():scenario==3?(ItemStack)get.invoke(plugin,"farmstead_feast:camp_oven"):new ItemStack(Material.PLAYER_HEAD);
            if(scenario==0)invalid.editPersistentDataContainer(data->data.set(mealKey,org.bukkit.persistence.PersistentDataType.BYTE_ARRAY,new byte[]{1,2,3}));
            if(scenario==1)invalid.editPersistentDataContainer(data->data.set(containerKey,org.bukkit.persistence.PersistentDataType.STRING,"unknown_material"));
            if(scenario==2)invalid.editPersistentDataContainer(data->data.remove(containerKey));
            var grid=List.of(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(invalid),new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL),net.minecraft.world.item.ItemStack.EMPTY,net.minecraft.world.item.ItemStack.EMPTY);
            check(!recipe.matches(net.minecraft.world.item.crafting.CraftingInput.of(2,2,grid),player.level()),"Malformed, empty and plain-head ovens cannot produce meals");
        }
        var grid=List.of(original.copy(),new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL),new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.DIRT),net.minecraft.world.item.ItemStack.EMPTY);
        check(!recipe.matches(net.minecraft.world.item.crafting.CraftingInput.of(2,2,grid),player.level()),"Serving rejects extra occupied slots");
        grid=List.of(original.copy(),original.copy(),new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL),net.minecraft.world.item.ItemStack.EMPTY);
        check(!recipe.matches(net.minecraft.world.item.crafting.CraftingInput.of(2,2,grid),player.level()),"Serving rejects two filled pots");
        var bottlePot=pot.asOne();bottlePot.editPersistentDataContainer(data->data.set(containerKey,org.bukkit.persistence.PersistentDataType.STRING,"GLASS_BOTTLE"));
        var bottleInput=net.minecraft.world.item.crafting.CraftingInput.of(2,2,List.of(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(bottlePot),new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.GLASS_BOTTLE),net.minecraft.world.item.ItemStack.EMPTY,net.minecraft.world.item.ItemStack.EMPTY));
        check(manager.getRecipeFor(net.minecraft.world.item.crafting.RecipeType.CRAFTING,bottleInput,player.level()).orElseThrow().id().equals(key),"Dynamic native matching uses saved non-bowl containers");
        var p=player.getBukkitEntity();var before=player.containerMenu;
        p.getWorld().getBlockAt(12,84,12).setType(Material.CRAFTING_TABLE);
        for(int width:new int[]{2,3}){
            p.getInventory().clear();net.minecraft.world.inventory.AbstractCraftingMenu menu=width==2?player.inventoryMenu:new net.minecraft.world.inventory.CraftingMenu(119,player.getInventory(),net.minecraft.world.inventory.ContainerLevelAccess.create(player.level(),new net.minecraft.core.BlockPos(12,84,12)));player.containerMenu=menu;
            var slots=menu.getInputGridSlots();for(var cell:slots)cell.set(net.minecraft.world.item.ItemStack.EMPTY);
            slots.get(0).set(original.copy());slots.get(1).set(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL,3));menu.slotsChanged(slots.get(0).container);
            check(!menu.getSlot(0).getItem().isEmpty(),"Native crafting menu previews stored meal "+width);
            menu.clicked(0,0,net.minecraft.world.inventory.ContainerInput.PICKUP,player);
            check(org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(menu.getCarried()).equals(meal.asOne()),"Native click takes exactly one saved meal "+width);menu.setCarried(net.minecraft.world.item.ItemStack.EMPTY);
            check(slots.get(1).getItem().getCount()==2&&ItemStack.deserializeBytes(org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(slots.get(0).getItem()).getPersistentDataContainer().get(mealKey,org.bukkit.persistence.PersistentDataType.BYTE_ARRAY)).getAmount()==2,"Native click consumes one container and returns remaining pot "+width);
            menu.clicked(0,0,net.minecraft.world.inventory.ContainerInput.QUICK_MOVE,player);
            check(slots.get(1).getItem().isEmpty()&&!menu.getSlot(0).hasItem(),"Shift serving stops at the final stored meal "+width);
            check(p.getInventory().all(meal.getType()).values().stream().filter(s->s.isSimilar(meal)).mapToInt(ItemStack::getAmount).sum()==2,"Shift serving yields the two remaining meals exactly "+width);
            var emptyPot=org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(slots.get(0).getItem());check(!emptyPot.getPersistentDataContainer().has(mealKey)&&emptyPot.getPersistentDataContainer().get(keepKey,org.bukkit.persistence.PersistentDataType.INTEGER)==73,"Final serving retains the empty named oven and unrelated data "+width);
            for(var cell:slots)cell.set(net.minecraft.world.item.ItemStack.EMPTY);menu.setCarried(net.minecraft.world.item.ItemStack.EMPTY);
        }
        p.getInventory().clear();var menu=player.inventoryMenu;player.containerMenu=menu;
        var legacy=original.copyWithCount(2);legacy.remove(net.minecraft.core.component.DataComponents.MAX_STACK_SIZE);menu.getSlot(1).set(legacy);menu.getSlot(2).set(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL,3));menu.slotsChanged(menu.getSlot(1).container);
        menu.clicked(0,0,net.minecraft.world.inventory.ContainerInput.PICKUP,player);
        var savedPots=new ArrayList<ItemStack>();savedPots.add(org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(menu.getSlot(1).getItem()));
        p.getInventory().all(Material.PLAYER_HEAD).values().forEach(savedPots::add);int mealsLeft=0,potsLeft=0;
        for(var savedPot:savedPots){potsLeft+=savedPot.getAmount();var bytes=savedPot.getPersistentDataContainer().get(mealKey,org.bukkit.persistence.PersistentDataType.BYTE_ARRAY);if(bytes!=null)mealsLeft+=savedPot.getAmount()*ItemStack.deserializeBytes(bytes).getAmount();}
        check(potsLeft==2&&mealsLeft==5&&org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(menu.getCarried()).equals(meal.asOne()),"Legacy stacked pots conserve both ovens and all six meals after one serving");
        for(var cell:menu.getInputGridSlots())cell.set(net.minecraft.world.item.ItemStack.EMPTY);menu.setCarried(net.minecraft.world.item.ItemStack.EMPTY);player.containerMenu=before;p.getInventory().clear();p.getWorld().getBlockAt(12,84,12).setType(Material.AIR);
        var world=p.getWorld();var at=world.getBlockAt(8,84,14);var output=world.getBlockAt(8,84,13);at.setType(Material.CRAFTER);output.setType(Material.BARREL);
        var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var pos=new net.minecraft.core.BlockPos(8,84,14);var crafter=(net.minecraft.world.level.block.entity.CrafterBlockEntity)level.getBlockEntity(pos);
        crafter.setItem(0,original.copy());crafter.setItem(1,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL,3));
        var dispense=net.minecraft.world.level.block.CrafterBlock.class.getDeclaredMethod("dispenseFrom",net.minecraft.world.level.block.state.BlockState.class,net.minecraft.server.level.ServerLevel.class,net.minecraft.core.BlockPos.class);dispense.setAccessible(true);dispense.invoke(net.minecraft.world.level.block.Blocks.CRAFTER,level.getBlockState(pos),level,pos);
        var produced=new ArrayList<ItemStack>();for(var stack:((org.bukkit.block.Barrel)output.getState()).getInventory().getContents())if(stack!=null&&!stack.isEmpty())produced.add(stack);
        for(int i=0;i<crafter.getContainerSize();i++)if(!crafter.getItem(i).isEmpty())produced.add(org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(crafter.getItem(i)));
        check(produced.stream().filter(s->s.isSimilar(meal)).mapToInt(ItemStack::getAmount).sum()==1,"Native automatic crafter produces exactly one saved meal");
        var returned=produced.stream().filter(s->s.getType()==Material.PLAYER_HEAD).toList();check(returned.size()==1&&ItemStack.deserializeBytes(returned.getFirst().getPersistentDataContainer().get(mealKey,org.bukkit.persistence.PersistentDataType.BYTE_ARRAY)).getAmount()==2,"Native automatic crafter returns one pot with the other two meals");
        check(crafter.getItem(1).getCount()==2,"Native automatic crafter consumes one serving container");
        ((org.bukkit.block.Barrel)output.getState()).getInventory().clear();crafter.clearContent();at.setType(Material.AIR);output.setType(Material.AIR);validatedRecipes.add("farmersdelight:food_serving");
    }
    void ovenRecipeChecks(Object ovens,Object oven,org.bukkit.plugin.Plugin plugin,java.lang.reflect.Method itemMethod)throws ReflectiveOperationException{
        JsonArray recipes;try(var in=((JavaPlugin)plugin).getResource("recipes.json");var reader=new InputStreamReader(in,StandardCharsets.UTF_8)){recipes=JsonParser.parseReader(reader).getAsJsonObject().getAsJsonArray("camp_oven");}catch(IOException e){throw new UncheckedIOException(e);}
        var inventory=((InventoryHolder)oven).getInventory();var tick=ovens.getClass().getDeclaredMethod("tick",oven.getClass());tick.setAccessible(true);int[] slots={1,2,3,10,11,12};
        for(var value:recipes)for(boolean shelf:new boolean[]{false,true}){var row=value.getAsJsonObject();if(!row.get("distinct_slots").getAsBoolean())continue;
            if(shelf&&row.getAsJsonArray("ingredient_groups").asList().stream().noneMatch(g->g.getAsJsonArray().asList().stream().anyMatch(id->id.getAsString().equals("minecraft:shelf_mushroom"))))continue;
            for(int slot:slots)inventory.setItem(slot,null);for(int slot:new int[]{7,23,25})inventory.setItem(slot,null);setField(oven,"meal",null);setField(oven,"progress",0);
            Set<Integer> shelfSlots=new HashSet<>();int i=0;for(var group:row.getAsJsonArray("ingredient_groups")){
                boolean useShelf=shelf&&group.getAsJsonArray().asList().stream().anyMatch(id->id.getAsString().equals("minecraft:shelf_mushroom"));
                int slot=slots[i++];if(useShelf)shelfSlots.add(slot);
                inventory.setItem(slot,((ItemStack)itemMethod.invoke(plugin,useShelf?"minecraft:shelf_mushroom":group.getAsJsonArray().get(0).getAsString())).asQuantity(useShelf?2:1));
            }
            for(int time=0;time<row.get("cooking_ticks").getAsInt();time++)tick.invoke(ovens,oven);
            int count=row.get("quantity").getAsInt();var expected=stack(row.getAsJsonObject("stack"));String source=row.get("source_recipe").getAsString();
            if(!row.get("serving_container").isJsonNull()){
                check(field(oven,"meal") instanceof ItemStack meal&&meal.isSimilar(expected)&&meal.getAmount()==count,"FD meal buffer output "+source);
                check(inventory.getItem(25)==null,"Container required "+source);
                inventory.setItem(23,((ItemStack)itemMethod.invoke(plugin,row.get("serving_container").getAsString())).asQuantity(count));tick.invoke(ovens,oven);
            }
            check(inventory.getItem(25)!=null&&inventory.getItem(25).isSimilar(expected)&&inventory.getItem(25).getAmount()==count,"Complete Camp Oven route "+source);
            for(int slot:slots){var remaining=inventory.getItem(slot);
                check(shelfSlots.contains(slot)?remaining!=null&&remaining.getType()==Material.SHELF_MUSHROOM&&remaining.getAmount()==1:remaining==null,"Distinct FD slot consumed exactly once, preserving surplus shelf mushrooms "+source+" shelf="+shelf);
            }
            validatedRecipes.add(source);
        }
    }
    void mushroomDiscoveryChecks(net.minecraft.server.level.ServerPlayer player){
        var server=player.level().getServer();player.getBukkitEntity().getInventory().clear();
        for(String category:List.of("mushroom","vegetable")){
            var advancement=server.getAdvancements().get(net.minecraft.resources.Identifier.parse("cnk:cookbook/any_"+category+"/item"));
            for(String key:advancement.value().criteria().keySet())player.getAdvancements().revoke(advancement,key);
        }
        player.getBukkitEntity().getInventory().setItemInMainHand(new ItemStack(Material.SHELF_MUSHROOM));
        net.minecraft.advancements.triggers.CriteriaTriggers.INVENTORY_CHANGED.trigger(player,player.getInventory(),player.getMainHandItem());
        for(String category:List.of("mushroom","vegetable")){
            var advancement=server.getAdvancements().get(net.minecraft.resources.Identifier.parse("cnk:cookbook/any_"+category+"/item"));
            check(player.getAdvancements().getOrStartProgress(advancement).isDone(),"Native Shelf Mushroom pickup discovers Any "+category);
        }
    }
    void feastDiscoveryChecks(net.minecraft.server.level.ServerPlayer player,net.minecraft.commands.CommandSourceStack source,List<net.minecraft.network.protocol.Packet<?>> packets){
        var server=player.level().getServer();JsonObject manifest;
        try(var in=((JavaPlugin)Bukkit.getPluginManager().getPlugin("FarmsteadFeast")).getResource("recipes.json");var reader=new InputStreamReader(in,StandardCharsets.UTF_8)){manifest=JsonParser.parseReader(reader).getAsJsonObject();}catch(IOException error){throw new UncheckedIOException(error);}
        for(var value:manifest.getAsJsonArray("feasts")){
            String id=value.getAsJsonObject().get("item").getAsString();if(!id.startsWith("farmstead_feast:"))continue;
            String name=id.split(":")[1];var advancement=server.getAdvancements().get(net.minecraft.resources.Identifier.parse("farmstead_feast:cookbook/"+name+"/item"));
            check(advancement!=null,"Whole feast has discovery advancement "+id);
            player.getAdvancements().revoke(advancement,"requirement");player.getBukkitEntity().getInventory().clear();
            player.getBukkitEntity().getInventory().setItemInMainHand(new ItemStack(Material.PLAYER_HEAD));
            net.minecraft.advancements.triggers.CriteriaTriggers.INVENTORY_CHANGED.trigger(player,player.getInventory(),player.getMainHandItem());
            check(!player.getAdvancements().getOrStartProgress(advancement).isDone(),"Plain carrier does not unlock feast "+id);
            player.getBukkitEntity().getInventory().setItemInMainHand(stack(manifest.getAsJsonObject("items").getAsJsonObject(id).getAsJsonObject("stack")).asOne());
            net.minecraft.advancements.triggers.CriteriaTriggers.INVENTORY_CHANGED.trigger(player,player.getInventory(),player.getMainHandItem());
            check(player.getAdvancements().getOrStartProgress(advancement).isDone(),"Actual whole feast unlocks on inventory change "+id);
            var lookup=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:cookbook")).getCompoundOrEmpty("page_lookup");
            if(!lookup.contains("item.farmstead_feast."+name))continue;
            server.getCommands().performPrefixedCommand(source,"execute store result score @s cnk.cookbook_current_page run data get storage cnk:cookbook page_lookup.\"item.farmstead_feast."+name+"\"");
            packets.clear();server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/open");
            check(packets.stream().anyMatch(p->p instanceof net.minecraft.network.protocol.common.ClientboundShowDialogPacket),"Discovered feast page sends a dialog "+id);
            var data=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("cookbook").getCompoundOrEmpty("data");
            check(data.getStringOr("page_name","").equals("item.farmstead_feast."+name),"Feast page result becomes known instead of question mark "+id);
        }
    }
    int kindForBenchmark(Block block,boolean snapshot){return ((Barrel)block.getState(snapshot)).getPersistentDataContainer().getKeys().size();}

    void cabinetChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var cabinets=field(plugin,"cabinets");var type=cabinets.getClass();
        var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var names=(Set<String>)field(cabinets,"names");var loaded=(Map<?,?>)field(cabinets,"loaded");
        var render=type.getDeclaredMethod("render",org.bukkit.block.Block.class);render.setAccessible(true);
        var load=type.getDeclaredMethod("load",Chunk.class);load.setAccessible(true);
        var explosion=type.getDeclaredMethod("explosion",List.class,float.class);explosion.setAccessible(true);
        var p=player.getBukkitEntity();var world=p.getWorld();var base=world.getBlockAt(8,85,8);base.setType(Material.STONE);var block=base.getRelative(BlockFace.UP);var at=block.getLocation().add(.5,.5,.5);
        player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.setShiftKeyDown(false);p.getInventory().clear();
        for(String name:names){
            block.setType(Material.AIR);clearDrops(at);player.setPos(8.5,87,6.5);player.setYRot(0);player.setXRot(80);
            var item=(ItemStack)get.invoke(plugin,"farmstead_feast:"+name);item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Stored "+name));
            p.getInventory().setItemInMainHand(item.asQuantity(2));
            var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(8.5,86,8.5),net.minecraft.core.Direction.UP,new net.minecraft.core.BlockPos(8,85,8),false);
            if(name.equals("oak_cabinet")){
                denyPlacement=true;player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);denyPlacement=false;
                check(block.isEmpty()&&p.getInventory().getItemInMainHand().getAmount()==2,"Protected native cabinet placement preserves both items");
            }
            player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);
            check(block.getState() instanceof Barrel,"Cabinet uses real native storage "+name);check(p.getInventory().getItemInMainHand().getAmount()==1,"Native cabinet placement consumes one "+name);
            check(((org.bukkit.block.data.Directional)block.getBlockData()).getFacing()==BlockFace.NORTH,"Cabinet faces horizontally opposite player even looking down "+name);
            var barrel=(Barrel)block.getState();check(barrel.getInventory().getSize()==27,"Cabinet has source 27 slots "+name);check(barrel.customName().equals(item.getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME)),"Cabinet preserves custom title "+name);
            barrel.getInventory().setItem(0,new ItemStack(Material.DIAMOND,7));barrel.getInventory().setItem(26,new ItemStack(Material.BARREL,2));
            var id=barrel.getPersistentDataContainer().get(new NamespacedKey(plugin,"cabinet_display"),org.bukkit.persistence.PersistentDataType.STRING);var display=(org.bukkit.entity.ItemDisplay)world.getEntity(UUID.fromString(id));
            check(display!=null&&display.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().equals("farmstead_feast:"+name),"Cabinet renders original closed model "+name);
            check(display.getBrightness()!=null&&display.getBrightness().getSkyLight()>0,"Cabinet samples daylight outside its opaque carrier "+name);
            check(Math.abs(display.getTransformation().getScale().x-1.002f)<.00001,"Cabinet shell covers backing block without coplanar faces "+name);
            if(name.equals("oak_cabinet")){
                var contents=barrel.getInventory().getContents();var rich=new ItemStack(Material.PAPER,64);var meta=rich.getItemMeta();
                meta.getPersistentDataContainer().set(new NamespacedKey(this,"performance_fixture"),org.bukkit.persistence.PersistentDataType.STRING,"Nested stored item data ".repeat(256));rich.setItemMeta(meta);
                try{
                    for(int slot=0;slot<27;slot++)barrel.getInventory().setItem(slot,rich.clone());
                    var before=barrel.getInventory().getItem(13).serializeAsBytes();var tick=type.getDeclaredMethod("tick");tick.setAccessible(true);
                    for(int i=0;i<10;i++)tick.invoke(cabinets);
                    check(Arrays.equals(before,barrel.getInventory().getItem(13).serializeAsBytes()),"Repeated live cabinet rendering preserves stored item metadata and counts exactly");
                    check(id.equals(((Barrel)block.getState()).getPersistentDataContainer().get(new NamespacedKey(plugin,"cabinet_display"),org.bukkit.persistence.PersistentDataType.STRING)),"Repeated live cabinet reads preserve the display identity");
                    var timings=new JsonObject();
                    for(boolean snapshot:new boolean[]{true,false}){
                        for(int i=0;i<200;i++)kindForBenchmark(block,snapshot);
                        var samples=new JsonArray();
                        for(int round=0;round<5;round++){long start=System.nanoTime();for(int i=0;i<1000;i++)kindForBenchmark(block,snapshot);samples.add(System.nanoTime()-start);}
                        timings.add(snapshot?"snapshot_ns_per_1000_reads":"live_ns_per_1000_reads",samples);
                    }
                    timings.addProperty("fixture","One full 27-slot cabinet with 64 named-data paper items per slot; read-only same-thread microbenchmark, not a server-wide speedup.");
                    try{java.nio.file.Files.writeString(java.nio.file.Path.of("cabinet-performance-probe.json"),timings.toString(),StandardCharsets.UTF_8);}catch(IOException error){throw new UncheckedIOException(error);}
                }finally{barrel.getInventory().setContents(contents);}
            }
            barrel.open();render.invoke(cabinets,block);check(display.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().equals("farmstead_feast:"+name+"_open"),"Cabinet renders original open model "+name);barrel.close();
            var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var state=level.getBlockState(new net.minecraft.core.BlockPos(8,86,8));
            check(state.hasAnalogOutputSignal()&&net.minecraft.world.inventory.AbstractContainerMenu.getRedstoneSignalFromBlockEntity(level.getBlockEntity(new net.minecraft.core.BlockPos(8,86,8)))>0,"Native cabinet comparator reads contents "+name);
            if(name.equals("oak_cabinet")){
                base.setType(Material.HOPPER);var hopper=(net.minecraft.world.level.block.entity.HopperBlockEntity)level.getBlockEntity(new net.minecraft.core.BlockPos(8,85,8));
                check(net.minecraft.world.level.block.entity.HopperBlockEntity.suckInItems(level,hopper),"Native hopper extracts from cabinet");
                check(barrel.getInventory().getItem(0).getAmount()==6&&((Hopper)base.getState()).getInventory().getItem(0).getAmount()==1,"Hopper extraction conserves seven diamonds");
                ((Hopper)base.getState()).getInventory().clear();base.setType(Material.STONE);
                var above=block.getRelative(BlockFace.UP);above.setType(Material.HOPPER);((Hopper)above.getState()).getInventory().setItem(0,new ItemStack(Material.DIAMOND));
                var hopperPos=new net.minecraft.core.BlockPos(8,87,8);var top=(net.minecraft.world.level.block.entity.HopperBlockEntity)level.getBlockEntity(hopperPos);top.setCooldown(0);
                net.minecraft.world.level.block.entity.HopperBlockEntity.pushItemsTick(level,hopperPos,level.getBlockState(hopperPos),top);
                check(barrel.getInventory().getItem(0).getAmount()==7&&((Hopper)above.getState()).getInventory().isEmpty(),"Native hopper inserts into cabinet without loss or duplication");above.setType(Material.AIR);
            }
            loaded.clear();load.invoke(cabinets,block.getChunk());barrel=(Barrel)block.getState();check(barrel.getInventory().getItem(0).getAmount()==7&&barrel.getInventory().getItem(26).getAmount()==2,"Cabinet reload retains exact inventory "+name);
            p.setGameMode(GameMode.CREATIVE);p.getInventory().clear();var pick=new io.papermc.paper.event.player.PlayerPickBlockEvent(p,block,new ItemStack(Material.BARREL),false,0,-1);Bukkit.getPluginManager().callEvent(pick);check(pick.isCancelled()&&p.getInventory().getItemInMainHand().isSimilar(item),"Cabinet pick returns the named canonical wood variant "+name);
            if(name.equals("oak_cabinet")){
                p.getInventory().clear();var copy=new io.papermc.paper.event.player.PlayerPickBlockEvent(p,block,new ItemStack(Material.BARREL),true,0,-1);Bukkit.getPluginManager().callEvent(copy);var copied=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(p.getInventory().getItemInMainHand());
                check(copied.get(net.minecraft.core.component.DataComponents.CONTAINER).nonEmptyItemCopyStream().mapToInt(net.minecraft.world.item.ItemStack::getCount).sum()==9,"Control-pick cabinet retains all source inventory contents");
                check(!copied.get(net.minecraft.core.component.DataComponents.BLOCK_ENTITY_DATA).copyTagWithoutId().getCompoundOrEmpty("PublicBukkitValues").contains(new NamespacedKey(plugin,"cabinet_display").toString()),"Control-pick excludes the old cabinet display UUID");
                var copyBase=world.getBlockAt(12,85,8);copyBase.setType(Material.STONE,false);var copyBlock=copyBase.getRelative(BlockFace.UP);copyBlock.setType(Material.AIR,false);var copyHit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(12.5,86,8.5),net.minecraft.core.Direction.UP,new net.minecraft.core.BlockPos(12,85,8),false);player.gameMode.useItemOn(player,level,player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,copyHit);
                check(copyBlock.getState() instanceof Barrel cloned&&cloned.getInventory().getItem(0).getAmount()==7&&cloned.getInventory().getItem(26).getAmount()==2,"Native control-picked cabinet placement restores all nine stored items");p.breakBlock(copyBlock);clearDrops(copyBlock.getLocation());
            }
            p.setGameMode(GameMode.SURVIVAL);p.getInventory().clear();
            var inventory=barrel.getInventory();p.openInventory(inventory);check(p.getOpenInventory().getTopInventory().getSize()==27,"Cabinet opens native 3-row menu "+name);p.closeInventory();
            check(player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(8,86,8)),"Native player breaks cabinet "+name);
            var actual=drops(at);check(actual.stream().filter(e->e.getItemStack().isSimilar(item)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Native break returns exact named cabinet "+name+" drops="+actual.stream().map(Item::getItemStack).toList());
            check(actual.stream().filter(e->e.getItemStack().getType()==Material.DIAMOND).mapToInt(e->e.getItemStack().getAmount()).sum()==7,"Cabinet break scatters seven stored diamonds "+name);
            check(actual.stream().filter(e->e.getItemStack().getType()==Material.BARREL).filter(e->e.getItemStack().isSimilar(new ItemStack(Material.BARREL))).mapToInt(e->e.getItemStack().getAmount()).sum()==2,"Only stored ordinary barrels survive; backing barrel is replaced "+name);
            check(!display.isValid(),"Cabinet break removes display "+name);
        }
        block.setType(Material.AIR);clearDrops(at);var item=(ItemStack)get.invoke(plugin,"farmstead_feast:oak_cabinet");p.getInventory().setItemInMainHand(item);
        var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(8.5,86,8.5),net.minecraft.core.Direction.UP,new net.minecraft.core.BlockPos(8,85,8),false);
        player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);((Barrel)block.getState()).getInventory().setItem(0,new ItemStack(Material.EMERALD,9));
        explosion.invoke(cabinets,new ArrayList<>(List.of(block)),1f);check(block.isEmpty(),"Explosion removes cabinet block");
        check(drops(at).stream().filter(e->e.getItemStack().getType()==Material.EMERALD).mapToInt(e->e.getItemStack().getAmount()).sum()==9,"Explosion preserves all stored contents exactly once");
        check(drops(at).stream().anyMatch(e->e.getItemStack().isSimilar(item)),"Surviving explosion loot retains cabinet identity");
    }
    void crateChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var crates=field(plugin,"crates");var type=crates.getClass();
        var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var loaded=(Map<?,?>)field(crates,"loaded");var names=(Set<String>)field(crates,"names");
        var p=player.getBukkitEntity();var world=p.getWorld();var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();
        var base=world.getBlockAt(8,85,4);base.setType(Material.STONE);var block=base.getRelative(BlockFace.UP);var at=block.getLocation().add(.5,.5,.5);
        var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(8.5,86,4.5),net.minecraft.core.Direction.UP,new net.minecraft.core.BlockPos(8,85,4),false);
        var explosion=type.getDeclaredMethod("explosion",List.class,float.class);explosion.setAccessible(true);
        for(String name:names){if(!name.endsWith("_crate"))continue;
            block.setType(Material.AIR);clearDrops(at);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);p.getInventory().clear();player.setPos(8.5,87,2.5);player.setShiftKeyDown(false);
            var item=(ItemStack)get.invoke(plugin,"farmstead_feast:"+name);item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Harvest "+name));p.getInventory().setItemInMainHand(item.asQuantity(2));
            var carrier=net.minecraft.world.level.block.Block.byItem(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item).getItem());
            check(net.minecraft.world.entity.ai.village.poi.PoiTypes.forState(carrier.defaultBlockState()).isEmpty(),"Crate item placement cannot register a village workstation "+name);
            denyPlacement=true;player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);denyPlacement=false;
            check(block.isEmpty()&&p.getInventory().getItemInMainHand().getAmount()==2,"Protection prevents crate placement without consuming crops "+name);
            player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);
            check(block.getType()==Material.OAK_PLANKS&&!(block.getState() instanceof org.bukkit.inventory.InventoryHolder),"Crate has full wood collision and no container inventory "+name);
            check(p.getInventory().getItemInMainHand().getAmount()==1,"Native placement consumes exactly one crate "+name);
            var display=(org.bukkit.entity.ItemDisplay)loaded.values().stream().filter(e->((org.bukkit.entity.Entity)e).getLocation().getBlock().equals(block)).findFirst().orElseThrow();
            check(display.getItemStack().isSimilar(item),"Persistent crate anchor retains identity and custom name "+name);
            check(display.getBrightness()!=null&&display.getBrightness().getSkyLight()>0,"Crate uses ambient exterior lighting "+name);
            var pos=new net.minecraft.core.BlockPos(8,86,4);var state=level.getBlockState(pos);
            check(!state.hasAnalogOutputSignal()&&Math.abs(state.getDestroySpeed(level,pos)-2f)<.001,"Crate has source wood mining strength and no container comparator signal "+name);
            var burn=new org.bukkit.event.block.BlockBurnEvent(block,null);Bukkit.getPluginManager().callEvent(burn);check(burn.isCancelled(),"Fire cannot consume source nonflammable crop crate "+name);
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesUnloadEvent(block.getChunk(),List.of(display)));Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesLoadEvent(block.getChunk(),List.of(display)));
            check(loaded.containsValue(display)&&display.getItemStack().isSimilar(item),"Entity reload recovers crate solely from persistent anchor "+name);
            player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);p.getInventory().clear();
            var pick=new io.papermc.paper.event.player.PlayerPickBlockEvent(p,block,new ItemStack(Material.OAK_PLANKS),false,-1,0);pick.setTargetSlot(0);Bukkit.getPluginManager().callEvent(pick);
            check(pick.isCancelled()&&p.getInventory().getItemInMainHand().isSimilar(item),"Creative pick returns crate instead of backing planks "+name);
            player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);denyBreaking=true;player.gameMode.destroyBlock(pos);denyBreaking=false;
            check(block.getType()==Material.OAK_PLANKS&&display.isValid(),"Break protection retains crate and anchor "+name);
            check(player.gameMode.destroyBlock(pos),"Native survival mining breaks crate "+name);
            check(drops(at).stream().filter(e->e.getItemStack().isSimilar(item)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Native mining returns exactly one named crate "+name);
            check(drops(at).stream().noneMatch(e->e.getItemStack().getType()==Material.OAK_PLANKS)&&!display.isValid(),"Mining leaves no backing-block drop or orphan render "+name);
        }
        for(float yield:new float[]{1,0}){
            var expected=(ItemStack)get.invoke(plugin,"farmstead_feast:carrot_crate");clearDrops(at);p.getInventory().setItemInMainHand(expected);player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);
            var affected=new ArrayList<>(List.of(block));explosion.invoke(crates,affected,yield);
            check(block.isEmpty()&&affected.isEmpty(),"Explosion removes the crate exactly once");
            check(drops(at).stream().filter(e->e.getItemStack().isSimilar(expected)).mapToInt(e->e.getItemStack().getAmount()).sum()==(int)yield,"Explosion honors survival probability without leaking planks "+yield);
        }
        player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);clearDrops(at);
        p.getInventory().setItemInMainHand((ItemStack)get.invoke(plugin,"farmstead_feast:carrot_crate"));player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);
        var oldDisplay=(org.bukkit.entity.ItemDisplay)loaded.values().stream().filter(e->((org.bukkit.entity.Entity)e).getLocation().getBlock().equals(block)).findFirst().orElseThrow();
        check(player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(8,86,4)),"Creative mining removes a crate without a drop");
        p.getInventory().setItemInMainHand(new ItemStack(Material.OAK_PLANKS));player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);
        check(block.getType()==Material.OAK_PLANKS&&!oldDisplay.isValid()&&!loaded.containsValue(oldDisplay),"Immediate ordinary-block replacement cannot inherit a mined crate identity");
        check(drops(at).isEmpty(),"Creative break and replacement cannot duplicate a crate");block.setType(Material.AIR);
        player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        var piston=world.getBlockAt(4,86,12);piston.setType(Material.STICKY_PISTON);var direction=(org.bukkit.block.data.Directional)piston.getBlockData();direction.setFacing(BlockFace.EAST);piston.setBlockData(direction,false);
        var first=piston.getRelative(BlockFace.EAST);var second=first.getRelative(BlockFace.EAST);var third=second.getRelative(BlockFace.EAST);third.setType(Material.AIR);
        for(var entry:Map.of(first,"carrot_crate",second,"tomato_crate").entrySet()){
            entry.getKey().setType(Material.CHISELED_BOOKSHELF);var stack=(ItemStack)get.invoke(plugin,"farmstead_feast:"+entry.getValue());
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockPlaceEvent(entry.getKey(),entry.getKey().getState(),entry.getKey().getRelative(BlockFace.DOWN),stack,p,true,org.bukkit.inventory.EquipmentSlot.HAND));
        }
        var firstDisplay=(org.bukkit.entity.ItemDisplay)loaded.values().stream().filter(e->((org.bukkit.entity.Entity)e).getLocation().getBlock().equals(first)).findFirst().orElseThrow();
        var secondDisplay=(org.bukkit.entity.ItemDisplay)loaded.values().stream().filter(e->((org.bukkit.entity.Entity)e).getLocation().getBlock().equals(second)).findFirst().orElseThrow();
        var move=net.minecraft.world.level.block.piston.PistonBaseBlock.class.getDeclaredMethod("moveBlocks",net.minecraft.world.level.Level.class,net.minecraft.core.BlockPos.class,net.minecraft.core.Direction.class,boolean.class);move.setAccessible(true);var pistonPos=new net.minecraft.core.BlockPos(4,86,12);
        denyPiston=true;check(!(boolean)move.invoke(net.minecraft.world.level.block.Blocks.STICKY_PISTON,level,pistonPos,net.minecraft.core.Direction.EAST,true),"Protected native piston cannot move crates");denyPiston=false;
        check(firstDisplay.getLocation().getBlock().equals(first)&&secondDisplay.getLocation().getBlock().equals(second),"Cancelled piston preserves both anchors");
        check((boolean)move.invoke(net.minecraft.world.level.block.Blocks.STICKY_PISTON,level,pistonPos,net.minecraft.core.Direction.EAST,true),"Native piston pushes adjacent crop crates");
        check(firstDisplay.getLocation().getBlock().equals(second)&&secondDisplay.getLocation().getBlock().equals(third),"Piston moves both anchors without overwriting one another");
        for(var b:List.of(first,second,third)){var entity=level.getBlockEntity(new net.minecraft.core.BlockPos(b.getX(),b.getY(),b.getZ()));if(entity instanceof net.minecraft.world.level.block.piston.PistonMovingBlockEntity moving)moving.finalTick();}
        check(second.getType()==Material.OAK_PLANKS&&third.getType()==Material.OAK_PLANKS,"Piston settles native full-cube crate backings");
        check((boolean)move.invoke(net.minecraft.world.level.block.Blocks.STICKY_PISTON,level,pistonPos,net.minecraft.core.Direction.EAST,false),"Native sticky piston pulls a crate back");
        for(var b:List.of(first,second,third)){var entity=level.getBlockEntity(new net.minecraft.core.BlockPos(b.getX(),b.getY(),b.getZ()));if(entity instanceof net.minecraft.world.level.block.piston.PistonMovingBlockEntity moving)moving.finalTick();}
        check(firstDisplay.getLocation().getBlock().equals(first)&&secondDisplay.getLocation().getBlock().equals(third),"Retraction moves the pulled crate only");
        explosion.invoke(crates,new ArrayList<>(List.of(first,third)),0f);
        var wild=field(plugin,"wildPlants");var plant=wild.getClass().getDeclaredMethod("place",org.bukkit.block.Block.class,String.class,ItemStack.class);plant.setAccessible(true);
        var colonies=field(plugin,"colonies");var create=crates.getClass().getDeclaredMethod("create",org.bukkit.block.Block.class,String.class,ItemStack.class,BlockFace.class,boolean.class);create.setAccessible(true);var setAge=colonies.getClass().getDeclaredMethod("setAge",org.bukkit.block.Block.class,int.class);setAge.setAccessible(true);
        for(String name:List.of("wild_potatoes","brown_mushroom_colony")){
            for(var b:List.of(first,second,third))b.setType(Material.AIR,false);first.getRelative(BlockFace.DOWN).setType(Material.MYCELIUM,false);clearDrops(first.getLocation());var original=(ItemStack)get.invoke(plugin,"farmstead_feast:"+name);
            if(name.startsWith("wild_"))plant.invoke(wild,first,name,original);else{create.invoke(crates,first,name,original,BlockFace.UP,false);setAge.invoke(colonies,first,3);}
            var anchor=((Map<?,org.bukkit.entity.ItemDisplay>)loaded).values().stream().filter(e->e.getLocation().getBlock().equals(first)).findFirst().orElseThrow();
            denyPiston=true;try{check(!(boolean)move.invoke(net.minecraft.world.level.block.Blocks.STICKY_PISTON,level,pistonPos,net.minecraft.core.Direction.EAST,true),"Late protected piston preserves "+name);}finally{denyPiston=false;}
            check(anchor.isValid()&&anchor.getLocation().getBlock().equals(first),"Protected BREAK carrier retains its owned anchor "+name);
            check((boolean)move.invoke(net.minecraft.world.level.block.Blocks.STICKY_PISTON,level,pistonPos,net.minecraft.core.Direction.EAST,true),"Actual native piston destroys "+name);check(!anchor.isValid()&&!loaded.containsValue(anchor),"Destroyed plant anchor is removed instead of moved "+name);
            var results=drops(first.getLocation());if(name.endsWith("colony"))check(results.stream().filter(e->e.getItemStack().getType()==Material.BROWN_MUSHROOM).mapToInt(e->e.getItemStack().getAmount()).sum()==5,"Piston keeps source age+2 colony yield");else check(results.stream().anyMatch(e->e.getItemStack().getType()==Material.POTATO),"Piston keeps canonical wild potato loot");clearDrops(first.getLocation());
            for(var b:List.of(first,second,third)){var entity=level.getBlockEntity(new net.minecraft.core.BlockPos(b.getX(),b.getY(),b.getZ()));if(entity instanceof net.minecraft.world.level.block.piston.PistonMovingBlockEntity moving)moving.finalTick();b.setType(Material.AIR,false);}
        }
        piston.setType(Material.AIR);
    }
    void storageBlockChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var blocks=field(plugin,"crates");var loaded=(Map<?,?>)field(blocks,"loaded");
        var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var tick=blocks.getClass().getDeclaredMethod("tick");tick.setAccessible(true);
        var p=player.getBukkitEntity();var world=p.getWorld();var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var base=world.getBlockAt(12,86,8);base.setType(Material.STONE);
        player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.setShiftKeyDown(false);p.getInventory().clear();
        for(String name:List.of("rice_bag","straw_bale"))for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
            var target=base.getRelative(face);target.setType(Material.AIR);clearDrops(target.getLocation());player.setPos(12.5+face.getModX()*3,86+face.getModY()*3,8.5+face.getModZ()*3);
            var item=(ItemStack)get.invoke(plugin,"farmstead_feast:"+name);item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Packed "+name));
            boolean offhand=name.equals("straw_bale")&&face==BlockFace.NORTH;
            p.getInventory().setItemInMainHand(offhand?new ItemStack(Material.DIAMOND_AXE):item.asQuantity(2));p.getInventory().setItemInOffHand(offhand?item.asQuantity(2):null);
            var hand=offhand?net.minecraft.world.InteractionHand.OFF_HAND:net.minecraft.world.InteractionHand.MAIN_HAND;
            var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(12.5+face.getModX()*.5,86.5+face.getModY()*.5,8.5+face.getModZ()*.5),net.minecraft.core.Direction.valueOf(face.name()),new net.minecraft.core.BlockPos(12,86,8),false);
            player.gameMode.useItemOn(player,player.level(),player.getItemInHand(hand),hand,hit);
            check(target.getType()==(name.equals("rice_bag")?Material.WHITE_WOOL:Material.HAY_BLOCK),"Storage block uses source collision/mining backing "+name+" "+face);
            check((offhand?p.getInventory().getItemInOffHand():p.getInventory().getItemInMainHand()).getAmount()==1,"Native storage placement consumes one in the correct hand "+name+" "+face);
            if(offhand)check(p.getInventory().getItemInMainHand().getType()==Material.DIAMOND_AXE,"Offhand bale placement leaves main-hand tool intact");
            var display=(org.bukkit.entity.ItemDisplay)loaded.values().stream().filter(e->((org.bukkit.entity.Entity)e).getLocation().getBlock().equals(target)).findFirst().orElseThrow();
            if(name.equals("straw_bale")){
                Axis expected=face==BlockFace.UP||face==BlockFace.DOWN?Axis.Y:face==BlockFace.EAST||face==BlockFace.WEST?Axis.X:Axis.Z;
                check(((org.bukkit.block.data.Orientable)target.getBlockData()).getAxis()==expected,"Straw Bale follows vanilla clicked-face axis "+face);
                check(display.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().equals("farmstead_feast:straw_bale"+(expected==Axis.Y?"":"_horizontal")),"Bale uses original vertical/horizontal model "+face);
            }
            var burn=new org.bukkit.event.block.BlockBurnEvent(target,null);Bukkit.getPluginManager().callEvent(burn);check(burn.isCancelled()==name.equals("rice_bag"),"Storage block keeps source fire behavior "+name);
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesUnloadEvent(target.getChunk(),List.of(display)));Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesLoadEvent(target.getChunk(),List.of(display)));tick.invoke(blocks);check(loaded.containsValue(display),"Storage entity reload retains native block state "+name+" "+face);
            if(face==BlockFace.UP){
                var cow=world.spawn(target.getLocation().add(.5,4,.5),org.bukkit.entity.Cow.class);var health=cow.getHealth();var pos=new net.minecraft.core.BlockPos(target.getX(),target.getY(),target.getZ());var state=level.getBlockState(pos);
                state.getBlock().fallOn(level,state,pos,((org.bukkit.craftbukkit.entity.CraftEntity)cow).getHandle(),10d);
                check(Math.abs(health-cow.getHealth()-(name.equals("straw_bale")?1:7))<.001,"Native storage fall damage matches FD's hay reduction with 26.3 rounding "+name);cow.remove();
            }
            var pick=new io.papermc.paper.event.player.PlayerPickBlockEvent(p,target,new ItemStack(target.getType()),false,-1,0);pick.setTargetSlot(0);player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);p.getInventory().clear();Bukkit.getPluginManager().callEvent(pick);
            check(p.getInventory().getItemInMainHand().isSimilar(item),"Pick restores canonical storage item even when horizontal "+name+" "+face);
            player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);check(player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(target.getX(),target.getY(),target.getZ())),"Native storage mining succeeds "+name);
            check(drops(target.getLocation()).stream().filter(e->e.getItemStack().isSimilar(item)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Storage mining returns exact named canonical item "+name+" "+face);
        }
        var replaceable=base.getRelative(BlockFace.UP);replaceable.setType(Material.SHORT_GRASS,false);p.getInventory().setItemInMainHand((ItemStack)get.invoke(plugin,"farmstead_feast:straw_bale"));player.setPos(14.5,88,8.5);
        var grassHit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(12.9,87.5,8.5),net.minecraft.core.Direction.EAST,new net.minecraft.core.BlockPos(12,87,8),false);
        player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,grassHit);
        check(replaceable.getType()==Material.HAY_BLOCK&&((org.bukkit.block.data.Orientable)replaceable.getBlockData()).getAxis()==Axis.X,"Replacing grass preserves the actual clicked face, not the supporting-block direction");
        player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(12,87,8));
        // Replacing the old backing material before its deferred cleanup must retain the new owner.
        var target=base.getRelative(BlockFace.UP);target.setType(Material.AIR);player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);p.getInventory().setItemInMainHand((ItemStack)get.invoke(plugin,"farmstead_feast:rice_bag"));
        var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(12.5,87,8.5),net.minecraft.core.Direction.UP,new net.minecraft.core.BlockPos(12,86,8),false);player.setPos(12.5,89,6.5);
        player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(12,87,8));
        p.getInventory().setItemInMainHand((ItemStack)get.invoke(plugin,"farmstead_feast:carrot_crate"));player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);
        var replacement=(org.bukkit.entity.ItemDisplay)loaded.values().stream().filter(e->((org.bukkit.entity.Entity)e).getLocation().getBlock().equals(target)).findFirst().orElseThrow();
        Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{check(replacement.isValid()&&loaded.containsValue(replacement)&&target.getType()==Material.OAK_PLANKS,"Deferred old-bag cleanup cannot erase a replacement crate");replacement.remove();target.setType(Material.AIR);}),1);
        for(String name:List.of("rice_bag","straw_bale")){
            var furnace=world.getBlockAt(12,83,4);furnace.setType(Material.FURNACE);var inventory=((Furnace)furnace.getState()).getInventory();inventory.setSmelting(new ItemStack(Material.SAND));inventory.setFuel((ItemStack)get.invoke(plugin,"farmstead_feast:"+name));
            var pos=new net.minecraft.core.BlockPos(12,83,4);var nativeFurnace=(net.minecraft.world.level.block.entity.AbstractFurnaceBlockEntity)level.getBlockEntity(pos);
            net.minecraft.world.level.block.entity.AbstractFurnaceBlockEntity.serverTick(level,pos,level.getBlockState(pos),nativeFurnace);
            check(((Furnace)furnace.getState()).getBurnTime()==(name.equals("straw_bale")?1000:0),"Native furnace honors source storage fuel duration "+name);inventory.clear();furnace.setType(Material.AIR);
        }
        player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
    }
    void compostingChecks(net.minecraft.server.level.ServerPlayer player){
        var plugin=(JavaPlugin)Bukkit.getPluginManager().getPlugin("FarmsteadFeast");JsonObject manifest;
        try(var reader=new InputStreamReader(plugin.getResource("recipes.json"),StandardCharsets.UTF_8)){manifest=JsonParser.parseReader(reader).getAsJsonObject();}
        catch(IOException error){throw new IllegalStateException(error);}
        var world=Bukkit.getWorlds().getFirst();var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var pos=new net.minecraft.core.BlockPos(14,84,8);
        var composter=(net.minecraft.world.level.block.ComposterBlock)net.minecraft.world.level.block.Blocks.COMPOSTER;var property=net.minecraft.world.level.block.ComposterBlock.LEVEL;
        var p=player.getBukkitEntity();var server=level.getServer();var source=player.createCommandSourceStack().withPermission(server.createCommandSourceStack().permissions());
        player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.setPos(14.5,85,11);
        for(var entry:manifest.getAsJsonObject("compostables").entrySet()){
            String id=entry.getKey();var item=stack(manifest.getAsJsonObject("items").getAsJsonObject(id).getAsJsonObject("stack"));
            check(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item).has(net.minecraft.core.component.DataComponents.COMPOSTABLE),"Source compostable uses native component "+id);
            level.setBlock(pos,composter.defaultBlockState(),3);item.setAmount(Math.min(3,item.getMaxStackSize()));p.getInventory().setItemInMainHand(item);
            var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(14.5,85,8.5),net.minecraft.core.Direction.UP,pos,false);
            player.gameMode.useItemOn(player,level,player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);
            check(level.getBlockState(pos).getValue(property)==1,"Native composter guarantees first layer "+id);
            check(p.getInventory().getItemInMainHand().getAmount()==item.getAmount()-1,"Native composting consumes exactly one item "+id);
            level.setBlock(pos,composter.defaultBlockState(),3);var input=composter.getContainer(level.getBlockState(pos),level,pos);
            var nativeItem=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item.asOne());
            check(input.canPlaceItemThroughFace(0,nativeItem,net.minecraft.core.Direction.UP),"Native hopper input accepts canonical compostable "+id);
            check(!input.canPlaceItemThroughFace(0,nativeItem,net.minecraft.core.Direction.DOWN),"Composter retains top-only hopper input "+id);
            input.setItem(0,nativeItem);input.setChanged();
            check(level.getBlockState(pos).getValue(property)==1&&input.isEmpty(),"Native hopper composting consumes item and raises first layer "+id);
            if(entry.getValue().getAsDouble()==1){
                level.setBlock(pos,composter.defaultBlockState().setValue(property,5),3);var remaining=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(item);
                net.minecraft.world.level.block.ComposterBlock.insertItem(player,level.getBlockState(pos),level,remaining,pos);
                check(level.getBlockState(pos).getValue(property)==6&&remaining.getCount()==item.getAmount()-1,"Source 100-percent item always raises a nonempty composter "+id);
            }
            var expected=item.clone();expected.editMeta(meta->meta.displayName(net.kyori.adventure.text.Component.text("Saved "+id)));
            var old=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(expected);old.remove(net.minecraft.core.component.DataComponents.COMPOSTABLE);var legacy=org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(old);
            p.getInventory().setItemInMainHand(legacy);p.getInventory().setItemInOffHand(legacy.clone());p.getInventory().setItem(12,legacy.clone());
            var tool=new ItemStack(Material.DIAMOND_AXE);p.getInventory().setItem(13,tool);
            server.getCommands().performPrefixedCommand(source,"function farmstead_feast:composting/refresh");
            check(p.getInventory().getItemInMainHand().equals(expected)&&p.getInventory().getItemInOffHand().equals(expected)&&p.getInventory().getItem(12).equals(expected),"Old compostable refresh preserves names, counts and every other component "+id);
            check(p.getInventory().getItem(13).equals(tool),"Composting refresh leaves unrelated items intact "+id);
            server.getCommands().performPrefixedCommand(source,"function farmstead_feast:composting/refresh");
            check(p.getInventory().getItemInMainHand().equals(expected),"Composting refresh is idempotent "+id);
        }
        level.setBlock(pos,composter.defaultBlockState(),3);var input=composter.getContainer(level.getBlockState(pos),level,pos);
        check(!input.canPlaceItemThroughFace(0,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.POISONOUS_POTATO),net.minecraft.core.Direction.UP),"Plain food carrier gains no composting ability");
        level.setBlock(pos,composter.defaultBlockState().setValue(property,8),3);for(var drop:drops(world.getBlockAt(14,84,8).getLocation()))drop.remove();
        net.minecraft.world.level.block.ComposterBlock.extractProduce(player,level.getBlockState(pos),level,pos);
        check(level.getBlockState(pos).getValue(property)==0&&drops(world.getBlockAt(14,84,8).getLocation()).stream().anyMatch(e->e.getItemStack().getType()==Material.BONE_MEAL&&e.getItemStack().getAmount()==1),"Completed native compost returns one bone meal");
        level.setBlock(pos,net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),3);p.getInventory().clear();
    }
    void smithingChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var knife=(ItemStack)get.invoke(plugin,"cnk:diamond_knife");var canonical=(ItemStack)get.invoke(plugin,"cnk:netherite_knife");
        knife.editMeta(meta->{meta.displayName(net.kyori.adventure.text.Component.text("Kitchen heirloom"));meta.lore(List.of(net.kyori.adventure.text.Component.text("Keep this lore")));((org.bukkit.inventory.meta.Damageable)meta).setDamage(123);((org.bukkit.inventory.meta.Repairable)meta).setRepairCost(7);});
        knife.addUnsafeEnchantment(org.bukkit.enchantments.Enchantment.SHARPNESS,3);knife.addUnsafeEnchantment(org.bukkit.enchantments.Enchantment.UNBREAKING,2);
        var saved=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(knife);var data=saved.get(net.minecraft.core.component.DataComponents.CUSTOM_DATA).copyTag();data.putString("other_mod_data","keep");data.getCompoundOrEmpty("cnk").putString("custom_field","keep");saved.set(net.minecraft.core.component.DataComponents.CUSTOM_DATA,net.minecraft.world.item.component.CustomData.of(data));knife=org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(saved);
        var world=Bukkit.getWorlds().getFirst();var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var pos=new net.minecraft.core.BlockPos(12,84,12);world.getBlockAt(12,84,12).setType(Material.SMITHING_TABLE);
        var before=player.containerMenu;var menu=new net.minecraft.world.inventory.SmithingMenu(111,player.getInventory(),net.minecraft.world.inventory.ContainerLevelAccess.create(level,pos));player.containerMenu=menu;player.setPos(12.5,85,14.5);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        menu.getSlot(0).set(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.NETHERITE_UPGRADE_SMITHING_TEMPLATE,2));
        menu.getSlot(1).set(saved.copy());menu.getSlot(2).set(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.NETHERITE_INGOT,3));menu.slotsChanged(menu.getSlot(0).container);
        var result=org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(menu.getSlot(3).getItem());
        check(result.getType()==Material.NETHERITE_SWORD&&result.getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().equals("cnk:netherite_knife"),"Native smithing preview is canonical Netherite Knife immediately: "+result+" recipe="+((org.bukkit.inventory.SmithingInventory)menu.getBukkitView().getTopInventory()).getRecipe());
        var nms=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(result);var expected=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(canonical);
        for(var component:List.of(net.minecraft.core.component.DataComponents.MAX_DAMAGE,net.minecraft.core.component.DataComponents.ENCHANTABLE,net.minecraft.core.component.DataComponents.REPAIRABLE,net.minecraft.core.component.DataComponents.ATTRIBUTE_MODIFIERS,net.minecraft.core.component.DataComponents.ITEM_NAME))check(Objects.equals(nms.get(component),expected.get(component)),"Native smithing preview has canonical Netherite tier component "+component);
        for(var component:List.of(net.minecraft.core.component.DataComponents.DAMAGE,net.minecraft.core.component.DataComponents.ENCHANTMENTS,net.minecraft.core.component.DataComponents.CUSTOM_NAME,net.minecraft.core.component.DataComponents.LORE,net.minecraft.core.component.DataComponents.REPAIR_COST))check(Objects.equals(nms.get(component),saved.get(component)),"Smithing preserves user component "+component);
        var actual=nms.get(net.minecraft.core.component.DataComponents.CUSTOM_DATA).copyTag();
        check(actual.getCompoundOrEmpty("cnk").getBooleanOr("netherite",false)&&!actual.getCompoundOrEmpty("cnk").contains("diamond"),"Smithing replaces the CNK tier flag");
        check(actual.getStringOr("other_mod_data","").equals("keep")&&actual.getCompoundOrEmpty("cnk").getStringOr("custom_field","").equals("keep"),"Smithing preserves unrelated custom data at both nesting levels");
        check(menu.getSlot(0).getItem().getCount()==2&&menu.getSlot(1).getItem().getCount()==1&&menu.getSlot(2).getItem().getCount()==3,"Smithing preview consumes nothing");
        menu.clicked(3,0,net.minecraft.world.inventory.ContainerInput.PICKUP,player);
        check(org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(menu.getCarried()).equals(result),"Taking native smithing result returns exact preview");
        check(menu.getSlot(0).getItem().getCount()==1&&menu.getSlot(1).getItem().isEmpty()&&menu.getSlot(2).getItem().getCount()==2,"Native smithing consumes one template, knife and ingot");menu.setCarried(net.minecraft.world.item.ItemStack.EMPTY);
        for(var base:List.of(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.DIAMOND_SWORD),new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.DIAMOND_AXE))){
            menu.getSlot(1).set(base);menu.slotsChanged(menu.getSlot(0).container);var normal=menu.getSlot(3).getItem();check(!normal.isEmpty()&&!normal.has(net.minecraft.core.component.DataComponents.CUSTOM_DATA),"Ordinary diamond equipment keeps its native upgrade");check(normal.is(base.is(net.minecraft.world.item.Items.DIAMOND_AXE)?net.minecraft.world.item.Items.NETHERITE_AXE:net.minecraft.world.item.Items.NETHERITE_SWORD),"Ordinary equipment upgrades into matching native tier");
        }
        menu.getSlot(1).set(saved.copy());menu.getSlot(0).set(net.minecraft.world.item.ItemStack.EMPTY);menu.slotsChanged(menu.getSlot(0).container);check(menu.getSlot(3).getItem().isEmpty(),"Netherite Knife requires its upgrade template");
        menu.getSlot(0).set(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.NETHERITE_UPGRADE_SMITHING_TEMPLATE));menu.getSlot(2).set(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.IRON_INGOT));menu.slotsChanged(menu.getSlot(0).container);check(menu.getSlot(3).getItem().isEmpty(),"Netherite Knife rejects wrong upgrade material");
        menu.getSlot(2).set(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.NETHERITE_INGOT));menu.getSlot(1).set(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy((ItemStack)get.invoke(plugin,"cnk:iron_knife")));menu.slotsChanged(menu.getSlot(0).container);check(menu.getSlot(3).getItem().isEmpty(),"Netherite upgrade rejects a lower-tier knife");
        for(int slot=0;slot<4;slot++)menu.getSlot(slot).set(net.minecraft.world.item.ItemStack.EMPTY);player.containerMenu=before;world.getBlockAt(12,84,12).setType(Material.AIR);
        validatedRecipes.add("farmersdelight:netherite_knife_smithing");
    }
    void placeTatami(net.minecraft.server.level.ServerPlayer player,org.bukkit.block.Block clicked,BlockFace face,ItemStack item){
        player.getBukkitEntity().getInventory().setItemInMainHand(item.asQuantity(2));player.setPos(clicked.getX()+.5+face.getModX()*3,clicked.getY()+face.getModY()*3,clicked.getZ()+.5+face.getModZ()*3);
        var point=new net.minecraft.world.phys.Vec3(clicked.getX()+.5+face.getModX()*.5,clicked.getY()+.5+face.getModY()*.5,clicked.getZ()+.5+face.getModZ()*.5);
        player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,new net.minecraft.world.phys.BlockHitResult(point,net.minecraft.core.Direction.valueOf(face.name()),new net.minecraft.core.BlockPos(clicked.getX(),clicked.getY(),clicked.getZ()),false));
    }
    void riceBaleChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var blocks=field(plugin,"crates");var type=blocks.getClass();var loaded=(Map<?,org.bukkit.entity.ItemDisplay>)field(blocks,"loaded");
        var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var item=(ItemStack)get.invoke(plugin,"farmstead_feast:rice_bale");item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Unthreshed Harvest"));
        var facing=type.getDeclaredMethod("facing",org.bukkit.entity.ItemDisplay.class);facing.setAccessible(true);var tick=type.getDeclaredMethod("tick");tick.setAccessible(true);
        var variants=(JsonObject)field(blocks,"riceVariants");var world=player.getBukkitEntity().getWorld();var base=world.getBlockAt(8,90,8);base.setType(Material.STONE);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
            var target=base.getRelative(face);target.setType(Material.AIR);clearDrops(target.getLocation());placeTatami(player,base,face,item);
            check(target.getType()==Material.HAY_BLOCK,"Rice Bale retains source hay fall/fire backing "+face);
            var display=loaded.values().stream().filter(e->e.getLocation().getBlock().equals(target)).findFirst().orElseThrow();check(facing.invoke(blocks,display)==face,"Rice Bale retains clicked face "+face);
            var variant=variants.getAsJsonObject("facing="+face.name().toLowerCase(java.util.Locale.ROOT));
            var expected=new org.joml.Quaternionf().rotationX((float)Math.toRadians(variant.has("x")?variant.get("x").getAsFloat():0));var actual=new org.joml.Quaternionf().rotationX((float)Math.toRadians(display.getPitch())).mul(display.getTransformation().getLeftRotation());
            check(Math.abs(expected.dot(actual))>.999,"Rice Bale uses original vertical rotation including down "+face);
            check(Math.abs(Math.IEEEremainder(display.getYaw()-180-(variant.has("y")?variant.get("y").getAsFloat():0),360))<.01,"Rice Bale compensates item-display half-turn for source horizontal rotation "+face);
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesUnloadEvent(target.getChunk(),List.of(display)));
            check(!loaded.containsValue(display),"Rice Bale unload releases only its own tracked anchor "+face);
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesLoadEvent(target.getChunk(),List.of(display)));tick.invoke(blocks);
            check(loaded.containsValue(display)&&facing.invoke(blocks,display)==face,"Rice Bale reload preserves source facing "+face);
            check(player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(target.getX(),target.getY(),target.getZ())),"Native Rice Bale break succeeds "+face);
            check(drops(target.getLocation()).stream().anyMatch(e->e.getItemStack().equals(item)),"Rice Bale break restores original item/name "+face);clearDrops(target.getLocation());
        }
    }
    void soilColonyChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var blocks=field(plugin,"crates");var soils=field(plugin,"soils");var colonies=field(plugin,"colonies");
        var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var create=blocks.getClass().getDeclaredMethod("create",Block.class,String.class,ItemStack.class,BlockFace.class,boolean.class);create.setAccessible(true);
        var transition=blocks.getClass().getDeclaredMethod("transition",Block.class,String.class);transition.setAccessible(true);
        var display=blocks.getClass().getDeclaredMethod("display",Block.class);display.setAccessible(true);
        var forget=blocks.getClass().getDeclaredMethod("forget",Block.class);forget.setAccessible(true);
        var tick=blocks.getClass().getDeclaredMethod("tick");tick.setAccessible(true);
        var randomTick=soils.getClass().getDeclaredMethod("randomTick",Block.class,net.minecraft.util.RandomSource.class);randomTick.setAccessible(true);
        var render=soils.getClass().getDeclaredMethod("render",Block.class);render.setAccessible(true);
        var chance=soils.getClass().getDeclaredMethod("chance",Block.class);chance.setAccessible(true);
        var grow=soils.getClass().getDeclaredMethod("grow",Block.class);grow.setAccessible(true);
        var setAge=colonies.getClass().getDeclaredMethod("setAge",Block.class,int.class);setAge.setAccessible(true);
        var age=colonies.getClass().getDeclaredMethod("age",Block.class);age.setAccessible(true);
        var colonyTick=colonies.getClass().getDeclaredMethod("randomTick",Block.class,net.minecraft.util.RandomSource.class);colonyTick.setAccessible(true);
        var use=colonies.getClass().getDeclaredMethod("use",Block.class,org.bukkit.entity.Player.class,EquipmentSlot.class);use.setAccessible(true);
        var world=player.getBukkitEntity().getWorld();var p=player.getBukkitEntity();player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);p.getInventory().clear();player.setShiftKeyDown(false);
        var soil=world.getBlockAt(4,96,4);for(int x=-2;x<=2;x++)for(int y=-1;y<=3;y++)for(int z=-2;z<=2;z++)soil.getRelative(x,y,z).setType(Material.AIR,false);
        var compost=(ItemStack)get.invoke(plugin,"farmstead_feast:organic_compost");compost.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Garden Soil"));
        var anchor=(org.bukkit.entity.ItemDisplay)create.invoke(blocks,soil,"organic_compost",compost,BlockFace.UP,false);
        var stageKey=new NamespacedKey(plugin,"compost_stage");
        for(int stage=0;stage<8;stage++){
            anchor.getPersistentDataContainer().set(stageKey,org.bukkit.persistence.PersistentDataType.INTEGER,stage);render.invoke(soils,soil);
            var at=new net.minecraft.core.BlockPos(soil.getX(),soil.getY(),soil.getZ());var state=player.level().getBlockState(at);
            check(state.getAnalogOutputSignal(player.level(),at,net.minecraft.core.Direction.NORTH)==8-stage,"Source compost comparator stage "+stage);
            var transfer=new org.bukkit.event.inventory.InventoryMoveItemEvent(((org.bukkit.block.Barrel)soil.getState()).getInventory(),new ItemStack(Material.BARRIER),Bukkit.createInventory(null,9),true);Bukkit.getPluginManager().callEvent(transfer);check(transfer.isCancelled(),"Compost backing markers cannot escape through hoppers "+stage);p.closeInventory();
        }
        float before=(float)chance.invoke(soils,soil);soil.getRelative(BlockFace.NORTH).setType(Material.WATER,false);check(Math.abs((float)chance.invoke(soils,soil)-before-.1f)<.0001,"Compost water contributes source ten percent once");soil.getRelative(BlockFace.NORTH).setType(Material.AIR,false);
        anchor.getPersistentDataContainer().set(stageKey,org.bukkit.persistence.PersistentDataType.INTEGER,7);
        var always=net.minecraft.util.RandomSource.create(0);for(int i=0;i<1000&&soil.getType()==Material.BARREL;i++)randomTick.invoke(soils,soil,always);
        check(soil.getType()==Material.DIRT,"Compost matures into native soil backing");check(anchor.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME).equals(compost.getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME)),"Compost conversion preserves custom names");
        for(var type:List.of(Material.DIRT,Material.PODZOL)){
            var replacement=soil.getState();replacement.setType(type);var ordinary=soil.getRelative(BlockFace.NORTH).getState();ordinary.setType(Material.PODZOL);
            var changes=new ArrayList<org.bukkit.block.BlockState>(List.of(replacement,ordinary));
            var tree=new org.bukkit.event.world.StructureGrowEvent(soil.getLocation(),org.bukkit.TreeType.MEGA_REDWOOD,true,p,changes);Bukkit.getPluginManager().callEvent(tree);
            check(!tree.getBlocks().contains(replacement)&&tree.getBlocks().contains(ordinary),"Tree soil conversion preserves only owned Rich Soil "+type);
        }
        soil.getRelative(BlockFace.UP).setType(Material.OAK_SAPLING,false);
        for(int attempt=0;attempt<64&&soil.getRelative(BlockFace.UP).getType()==Material.OAK_SAPLING;attempt++)grow.invoke(soils,soil.getRelative(BlockFace.UP));
        check(soil.getRelative(BlockFace.UP).getType()==Material.OAK_LOG&&soil.getType()==Material.DIRT&&display.invoke(blocks,soil)==anchor,"Actual native tree growth retains the Rich Soil anchor");
        for(int x=-4;x<=4;x++)for(int y=1;y<=10;y++)for(int z=-4;z<=4;z++)soil.getRelative(x,y,z).setType(Material.AIR,false);
        var plant=soil.getRelative(BlockFace.UP);placeTatami(player,soil,BlockFace.UP,new ItemStack(Material.BROWN_MUSHROOM));check(plant.getType()==Material.BROWN_MUSHROOM,"Ordinary mushroom can be planted on bright Rich Soil through native item use");randomTick.invoke(soils,soil,always);
        check((int)age.invoke(colonies,plant)==0&&display.invoke(blocks,plant)!=null,"Rich Soil converts planted mushroom to age zero colony");
        var colony=(org.bukkit.entity.ItemDisplay)display.invoke(blocks,plant);check(colony.getPassengers().stream().anyMatch(e->e instanceof org.bukkit.entity.Interaction),"Colony has source-sized interaction hitbox");
        var physics=new org.bukkit.event.block.BlockPhysicsEvent(plant,plant.getBlockData());Bukkit.getPluginManager().callEvent(physics);check(physics.isCancelled(),"Rich Soil supports native mushroom backing in bright light");
        for(int stage=0;stage<4;stage++){
            setAge.invoke(colonies,plant,stage);var hit=(org.bukkit.entity.Interaction)colony.getPassengers().getFirst();check(Math.abs(hit.getInteractionWidth()-(.5+stage*.125))<.001,"Colony source age hitbox "+stage);
            clearDrops(plant.getLocation());p.getInventory().setItemInMainHand(new ItemStack(Material.SHEARS));boolean used=(boolean)use.invoke(colonies,plant,p,EquipmentSlot.HAND);
            check(used==(stage>0),"Colony live shears age guard "+stage);
            if(stage>0){check((int)age.invoke(colonies,plant)==stage-1,"Live shears removes exactly one colony age "+stage);check(drops(plant.getLocation()).stream().mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Live shears returns exactly one mushroom "+stage);}
        }
        setAge.invoke(colonies,plant,3);clearDrops(plant.getLocation());p.getInventory().setItemInMainHand((ItemStack)get.invoke(plugin,"cnk:diamond_knife"));use.invoke(colonies,plant,p,EquipmentSlot.HAND);
        check((int)age.invoke(colonies,plant)==0&&drops(plant.getLocation()).stream().mapToInt(e->e.getItemStack().getAmount()).sum()==3,"Live knife resets colony and yields three additional mushrooms");
        p.getInventory().setItemInMainHand(new ItemStack(Material.BONE_MEAL,2));use.invoke(colonies,plant,p,EquipmentSlot.HAND);check((int)age.invoke(colonies,plant)>=1&&(int)age.invoke(colonies,plant)<=2&&p.getInventory().getItemInMainHand().getAmount()==1,"Colony bonemeal grows source one or two stages and consumes once");
        setAge.invoke(colonies,plant,3);use.invoke(colonies,plant,p,EquipmentSlot.HAND);check(p.getInventory().getItemInMainHand().getAmount()==1,"Mature colony never grows a native huge mushroom or consumes bonemeal");
        setAge.invoke(colonies,plant,0);var growthRandom=net.minecraft.util.RandomSource.create(4);for(int i=0;i<100;i++)colonyTick.invoke(colonies,plant,growthRandom);check((int)age.invoke(colonies,plant)==3,"Colony random ticks mature on Rich Soil");
        transition.invoke(blocks,soil,"organic_compost");setAge.invoke(colonies,plant,0);for(int i=0;i<100;i++)colonyTick.invoke(colonies,plant,net.minecraft.util.RandomSource.create(i));check((int)age.invoke(colonies,plant)==0,"Organic Compost supports colonies without random growth");
        for(String color:List.of("brown","red"))for(int stage=0;stage<4;stage++)for(boolean shear:List.of(false,true)){
            forget.invoke(blocks,plant);create.invoke(blocks,plant,color+"_mushroom_colony",get.invoke(plugin,"farmstead_feast:"+color+"_mushroom_colony"),BlockFace.UP,false);setAge.invoke(colonies,plant,stage);clearDrops(plant.getLocation());p.getInventory().setItemInMainHand(new ItemStack(shear?Material.SHEARS:Material.STICK));p.breakBlock(plant);
            var found=drops(plant.getLocation());check(found.size()==1,"Colony break emits exactly one stack "+color+stage+shear);var result=found.getFirst().getItemStack();check(result.getAmount()==(stage==3&&shear?1:stage+2),"Colony source break yield "+color+stage+shear);check(result.getType()==(stage==3&&shear?Material.CHISELED_BOOKSHELF:Material.valueOf(color.toUpperCase(java.util.Locale.ROOT)+"_MUSHROOM")),"Colony shears block vs mushroom identity "+color+stage+shear);
        }
        plant.setType(Material.AIR,false);transition.invoke(blocks,soil,"rich_soil");var hoedDisplay=(org.bukkit.entity.ItemDisplay)display.invoke(blocks,soil);check(hoedDisplay!=null&&hoedDisplay.isValid(),"Rich Soil has its live owned display before native hoe use");p.getInventory().setItemInMainHand(new ItemStack(Material.DIAMOND_HOE));var soilAt=new net.minecraft.core.BlockPos(soil.getX(),soil.getY(),soil.getZ());
        player.gameMode.useItemOn(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,new net.minecraft.world.phys.BlockHitResult(net.minecraft.world.phys.Vec3.atCenterOf(soilAt).add(0,.5,0),net.minecraft.core.Direction.UP,soilAt,false));
        var soilKind=blocks.getClass().getDeclaredMethod("kind",Block.class);soilKind.setAccessible(true);check(soil.getType()==Material.FARMLAND,"Actual native hoe tills Rich Soil");check(hoedDisplay.isValid()&&"rich_soil_farmland".equals(soilKind.invoke(blocks,soil)),"Accepted native hoe converts the existing rich anchor atomically");tick.invoke(blocks);check("rich_soil_farmland".equals(soilKind.invoke(blocks,soil)),"Rich farmland identity survives the station validation tick");render.invoke(soils,soil);
        var moisture=(org.bukkit.block.data.type.Farmland)soil.getBlockData();moisture.setMoisture(1);soil.setBlockData(moisture,false);randomTick.invoke(soils,soil,always);randomTick.invoke(soils,soil,always);check(soil.getType()==Material.FARMLAND&&((org.bukkit.block.data.type.Farmland)soil.getBlockData()).getMoisture()==0,"Dry Rich Farmland stays tilled at moisture zero");
        var trample=new org.bukkit.event.entity.EntityChangeBlockEvent(p,soil,Material.DIRT.createBlockData());Bukkit.getPluginManager().callEvent(trample);check(trample.isCancelled(),"Rich Farmland resists native trample");
        soil.getRelative(BlockFace.NORTH).setType(Material.WATER,false);randomTick.invoke(soils,soil,always);check(((org.bukkit.block.data.type.Farmland)soil.getBlockData()).getMoisture()==7,"Rich Farmland hydrates to source moisture seven");
        plant.setType(Material.WHEAT,false);p.getInventory().setItemInMainHand(new ItemStack(Material.BONE_MEAL,7));check((boolean)grow.invoke(soils,plant),"Rich Soil boosts native crop");check(p.getInventory().getItemInMainHand().getAmount()==7,"Automatic Rich Soil boost never consumes player bonemeal");plant.setType(Material.AIR,false);clearDrops(soil.getLocation());p.getInventory().setItemInMainHand(new ItemStack(Material.STICK));p.breakBlock(soil);check(drops(soil.getLocation()).stream().anyMatch(e->"farmstead_feast:rich_soil".equals(Objects.toString(e.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL),""))),"Rich Farmland drops canonical Rich Soil");clearDrops(soil.getLocation());
    }
    void wildPlantChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var wild=field(plugin,"wildPlants");var blocks=field(plugin,"crates");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var place=wild.getClass().getDeclaredMethod("place",Block.class,String.class,ItemStack.class);place.setAccessible(true);
        var loot=wild.getClass().getDeclaredMethod("loot",Block.class,ItemStack.class,org.bukkit.entity.Player.class,Float.class);loot.setAccessible(true);
        var boost=wild.getClass().getDeclaredMethod("boost",Block.class,boolean.class);boost.setAccessible(true);
        var survives=wild.getClass().getDeclaredMethod("survives",Block.class);survives.setAccessible(true);
        var display=blocks.getClass().getDeclaredMethod("display",Block.class);display.setAccessible(true);
        var states=(JsonObject)field(wild,"states");var p=player.getBukkitEntity();var world=p.getWorld();player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);p.getInventory().clear();var floor=world.getBlockAt(4,102,4);var plant=floor.getRelative(BlockFace.UP);
        for(int x=-5;x<=5;x++)for(int z=-5;z<=5;z++){floor.getRelative(x,0,z).setType(Material.SAND,false);for(int y=1;y<=4;y++)floor.getRelative(x,y,z).setType(Material.AIR,false);}
        for(String name:states.keySet()){
            floor.setType(name.equals("propelplant_cane")||name.equals("wild_ghost_peppers")?Material.CRIMSON_NYLIUM:name.equals("mature_dandelion")?Material.DIRT:Material.SAND,false);
            clearDrops(plant.getLocation());plant.setType(name.equals("wild_rice")?Material.WATER:Material.AIR,false);plant.getRelative(BlockFace.UP).setType(Material.AIR,false);
            var item=(ItemStack)get.invoke(plugin,"farmstead_feast:"+name);item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Garden "+name));placeTatami(player,floor,BlockFace.UP,item);
            var anchor=(org.bukkit.entity.ItemDisplay)display.invoke(blocks,plant);check(anchor!=null,"Native placement creates owned wild plant "+name);check((boolean)survives.invoke(wild,plant),"Wild plant accepts its source ground "+name);if(name.equals("mature_dandelion")){floor.setType(Material.SAND,false);check(!(boolean)survives.invoke(wild,plant),"Mature dandelion rejects sand like source FlowerBlock");floor.setType(Material.FARMLAND,false);check((boolean)survives.invoke(wild,plant),"Mature dandelion accepts source farmland");floor.setType(Material.DIRT,false);}check(p.getInventory().getItemInMainHand().getAmount()==1,"Wild plant native placement consumes one "+name);
            check(anchor.getPassengers().stream().anyMatch(e->e instanceof org.bukkit.entity.Interaction),"Wild plant has native-click interaction surface "+name);check(anchor.getScoreboardTags().contains("farmstead_feast.hidden_plant"),"Only owned plant backing is marked for packet masking "+name);
            if(name.equals("wild_rice")){check(((org.bukkit.block.data.Waterlogged)plant.getBlockData()).isWaterlogged()&&plant.getRelative(BlockFace.UP).getType()==Material.SMALL_DRIPLEAF,"Wild Rice retains paired waterlogged lower half");var harvest=(List<ItemStack>)loot.invoke(wild,plant,new ItemStack(Material.STICK),p,null);check(harvest.size()==1&&harvest.getFirst().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().equals("cnk:rice_seeds"),"Wild Rice provides canonical plantable rice seeds");}
            var sheared=(List<ItemStack>)loot.invoke(wild,plant,new ItemStack(Material.SHEARS),p,null);check(sheared.size()==1&&sheared.getFirst().getAmount()==1&&sheared.getFirst().isSimilar(item),"Native shears loot keeps exact wild plant identity "+name);
            var protectedInteraction=new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,new ItemStack(Material.BONE_MEAL,2),plant,BlockFace.UP,EquipmentSlot.HAND);p.getInventory().setItemInMainHand(new ItemStack(Material.BONE_MEAL,2));denyInteraction=true;try{Bukkit.getPluginManager().callEvent(protectedInteraction);check(p.getInventory().getItemInMainHand().getAmount()==2,"Protected wild plant bonemeal consumes nothing "+name);}finally{denyInteraction=false;}
            p.getInventory().setItemInMainHand(new ItemStack(Material.SHEARS));p.breakBlock(name.equals("wild_rice")?plant.getRelative(BlockFace.UP):plant);check(drops(plant.getLocation()).stream().filter(e->e.getItemStack().isSimilar(item)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Breaking with shears returns exactly one wild plant "+name);
            check(display.invoke(blocks,plant)==null,"Wild plant break removes anchor and passengers "+name);if(name.equals("wild_rice"))check(plant.getType()==Material.WATER&&plant.getRelative(BlockFace.UP).isEmpty(),"Upper Rice break restores lower source water without duplicate drops");
        }
        clearDrops(plant.getLocation());plant.setType(Material.AIR,false);floor.setType(Material.STONE,false);var flower=(ItemStack)get.invoke(plugin,"farmstead_feast:wild_cabbages");placeTatami(player,floor,BlockFace.UP,flower);check(display.invoke(blocks,plant)==null&&p.getInventory().getItemInMainHand().getAmount()==2,"Wild crop placement rejects source-invalid stone without consumption");
        floor.setType(Material.DIRT,false);place.invoke(wild,plant,"wild_cabbages",flower);p.getInventory().setItemInMainHand(new ItemStack(Material.BONE_MEAL,3));var meal=new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),plant,BlockFace.UP,EquipmentSlot.HAND);Bukkit.getPluginManager().callEvent(meal);check(p.getInventory().getItemInMainHand().getAmount()==2,"Wild plant bonemeal consumes the actual held stack once");
        p.getInventory().setItemInMainHand(new ItemStack(Material.STICK));p.breakBlock(plant);clearDrops(plant.getLocation());
    }
    void rottenTomatoChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var p=player.getBukkitEntity();var world=p.getWorld();var target=world.spawn(new org.bukkit.Location(world,28.5,180,28.5),org.bukkit.entity.Pillager.class);target.setAI(false);target.setGravity(false);var advancement=Bukkit.getAdvancement(new NamespacedKey("farmstead_feast","main/hit_raider_with_rotten_tomato"));check(advancement!=null,"Source rotten-tomato raider advancement exists");var progress=p.getAdvancementProgress(advancement);
        for(int test=0;test<3;test++){
            for(var criterion:progress.getAwardedCriteria())progress.revokeCriteria(criterion);target.setNoDamageTicks(0);player.setPos(28.5,180,25.5);player.setYRot(0);player.setXRot(0);player.setShiftKeyDown(false);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);var stack=test==0?new ItemStack(Material.SNOWBALL):(ItemStack)get.invoke(plugin,"cnk:rotten_tomato");p.getInventory().setItemInMainHand(stack.asQuantity(2));denyTomatoDamage=test==1;
            try{player.gameMode.useItem(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND);var projectile=world.getEntitiesByClass(org.bukkit.entity.Snowball.class).stream().filter(shot->p.equals(shot.getShooter())).findFirst().orElseThrow();var handle=((org.bukkit.craftbukkit.entity.CraftEntity)projectile).getHandle();for(int tick=0;tick<10&&projectile.isValid();tick++)handle.tick();check(!projectile.isValid(),"Actual thrown snowball reaches raider "+test);check(p.getInventory().getItemInMainHand().getAmount()==1,"Canonical projectile consumes one actual held item "+test);check(progress.isDone()==(test==2),test==0?"Ordinary snowball cannot earn FD rotten-tomato milestone":test==1?"Cancelled projectile damage cannot earn raider milestone":"Canonical rotten tomato earns milestone on accepted native raider hit");check(target.getHealth()==target.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue(),"Rotten tomato retains source zero health damage");}finally{denyTomatoDamage=false;}
        }
        target.remove();var blaze=world.spawn(new org.bukkit.Location(world,28.5,180,28.5),org.bukkit.entity.Blaze.class);blaze.setAI(false);blaze.setGravity(false);player.setPos(28.5,180,25.5);p.getInventory().setItemInMainHand(((ItemStack)get.invoke(plugin,"cnk:rotten_tomato")).asQuantity(2));player.gameMode.useItem(player,player.level(),player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND);var shot=world.getEntitiesByClass(org.bukkit.entity.Snowball.class).stream().filter(projectile->p.equals(projectile.getShooter())).findFirst().orElseThrow();var nativeShot=((org.bukkit.craftbukkit.entity.CraftEntity)shot).getHandle();for(int tick=0;tick<10&&shot.isValid();tick++)nativeShot.tick();check(!shot.isValid()&&blaze.getHealth()==blaze.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue(),"Canonical rotten tomato does not inherit vanilla snowball blaze damage");blaze.remove();p.getInventory().clear();
    }
    void tomatoChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var tomatoes=field(plugin,"tomatoes");var ropes=field(plugin,"ropes");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var cropAt=tomatoes.getClass().getDeclaredMethod("crop",org.bukkit.block.Block.class);cropAt.setAccessible(true);var age=tomatoes.getClass().getDeclaredMethod("age",org.bukkit.entity.ItemDisplay.class);age.setAccessible(true);var setAge=tomatoes.getClass().getDeclaredMethod("setAge",org.bukkit.entity.ItemDisplay.class,int.class);setAge.setAccessible(true);var randomTick=tomatoes.getClass().getDeclaredMethod("randomTick",org.bukkit.entity.ItemDisplay.class,net.minecraft.util.RandomSource.class);randomTick.setAccessible(true);var boost=tomatoes.getClass().getDeclaredMethod("boost",org.bukkit.block.Block.class);boost.setAccessible(true);var climb=tomatoes.getClass().getDeclaredMethod("climb",org.bukkit.entity.ItemDisplay.class);climb.setAccessible(true);var speed=tomatoes.getClass().getDeclaredMethod("buddingSpeed",org.bukkit.entity.ItemDisplay.class);speed.setAccessible(true);var restore=ropes.getClass().getDeclaredMethod("restore",org.bukkit.block.Block.class,ItemStack.class);restore.setAccessible(true);var p=player.getBukkitEntity();var world=p.getWorld();var floor=world.getBlockAt(28,160,28);var root=floor.getRelative(BlockFace.UP);
        for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++){var farmland=floor.getRelative(x,0,z);farmland.setType(Material.FARMLAND,false);var wet=(org.bukkit.block.data.type.Farmland)farmland.getBlockData();wet.setMoisture(7);farmland.setBlockData(wet,false);farmland.getRelative(BlockFace.UP).setType(Material.AIR,false);}
        java.util.function.Consumer<org.bukkit.block.Block> plant=block->Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"execute in "+world.getKey()+" positioned "+block.getX()+" "+block.getY()+" "+block.getZ()+" run function cnk:seeds/tomato/place");java.util.function.BiConsumer<org.bukkit.entity.ItemDisplay,String> function=(crop,name)->Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"execute as "+crop.getUniqueId()+" at @s run function "+name);
        plant.accept(root);var crop=(org.bukkit.entity.ItemDisplay)cropAt.invoke(tomatoes,root);check(crop!=null&&root.getType()==Material.WHEAT&&(int)age.invoke(tomatoes,crop)==0,"Canonical tomato seed places the same crop identity with FD budding stage0");check(Math.abs((float)speed.invoke(tomatoes,crop)-10)<.001,"Source hydrated nine-soil budding growth speed");
        plant.accept(root.getRelative(BlockFace.NORTH));plant.accept(root.getRelative(BlockFace.EAST));check(Math.abs((float)speed.invoke(tomatoes,crop)-5)<.001,"Source adjacent budding rows halve seedling growth speed");for(var block:List.of(root.getRelative(BlockFace.NORTH),root.getRelative(BlockFace.EAST))){var other=(org.bukkit.entity.ItemDisplay)cropAt.invoke(tomatoes,block);function.accept(other,"cnk:crops/tomato/break");clearDrops(block.getLocation());}
        var next=root.getState();var grown=(org.bukkit.block.data.Ageable)root.getBlockData();grown.setAge(1);next.setBlockData(grown);var growth=new org.bukkit.event.block.BlockGrowEvent(root,next);Bukkit.getPluginManager().callEvent(growth);check(growth.isCancelled(),"Owned tomato sensor cannot add a second independent wheat growth schedule");
        setAge.invoke(tomatoes,crop,3);var random=net.minecraft.util.RandomSource.create(1);for(int i=0;i<128&&(int)age.invoke(tomatoes,crop)==3;i++)randomTick.invoke(tomatoes,crop,random);check((int)age.invoke(tomatoes,crop)==4,"Budding stage3 converts to fruit stage0 without replanting");
        for(int i=0;i<32;i++){setAge.invoke(tomatoes,crop,0);check((boolean)boost.invoke(tomatoes,root),"Source seedling bonemeal succeeds");int stage=(int)age.invoke(tomatoes,crop);check(stage>=1&&stage<=4,"Source seedling bonemeal adds1..4");var data=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(crop.getItemStack()).get(net.minecraft.core.component.DataComponents.CUSTOM_MODEL_DATA);check(data!=null&&data.floats().getFirst()==stage,"Canonical model float updates immediately after FD bonemeal");}
        var dispenser=root.getRelative(BlockFace.WEST);dispenser.setType(Material.DISPENSER,false);var direction=(org.bukkit.block.data.Directional)dispenser.getBlockData();direction.setFacing(BlockFace.EAST);dispenser.setBlockData(direction,false);var dispenserInventory=((org.bukkit.block.Dispenser)dispenser.getState()).getInventory();dispenserInventory.setItem(0,new ItemStack(Material.BONE_MEAL,3));var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var dispensePos=new net.minecraft.core.BlockPos(dispenser.getX(),dispenser.getY(),dispenser.getZ());var nativeDispenser=(net.minecraft.world.level.block.DispenserBlock)net.minecraft.world.level.block.Blocks.DISPENSER;
        setAge.invoke(tomatoes,crop,0);nativeDispenser.dispenseFrom(level,level.getBlockState(dispensePos),dispensePos);check((int)age.invoke(tomatoes,crop)>=1&&(int)age.invoke(tomatoes,crop)<=4&&dispenserInventory.getItem(0).getAmount()==2,"Actual native dispenser grows FD seedling and consumes exactly one bonemeal");check(((org.bukkit.block.data.Ageable)root.getBlockData()).getAge()==0,"Native dispenser cannot leave an independent grown wheat sensor");
        setAge.invoke(tomatoes,crop,0);denyDispense=true;try{nativeDispenser.dispenseFrom(level,level.getBlockState(dispensePos),dispensePos);}finally{denyDispense=false;}check((int)age.invoke(tomatoes,crop)==0&&dispenserInventory.getItem(0).getAmount()==2,"Cancelled dispenser preserves crop stage and bonemeal");setAge.invoke(tomatoes,crop,7);nativeDispenser.dispenseFrom(level,level.getBlockState(dispensePos),dispensePos);check((int)age.invoke(tomatoes,crop)==7&&dispenserInventory.getItem(0).getAmount()==2,"Invalid ripe dispenser target consumes no bonemeal");dispenserInventory.clear();dispenser.setType(Material.AIR,false);
        setAge.invoke(tomatoes,crop,7);check(!(boolean)boost.invoke(tomatoes,root),"Mature tomato without a rope or unripe upper crop rejects further bonemeal");player.setPos(root.getX()+.5,root.getY(),root.getZ()-2);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.setShiftKeyDown(false);p.getInventory().setItemInMainHand(new ItemStack(Material.BONE_MEAL,3));p.addScoreboardTag("cnk.bonemeal_crop");try{function.accept(crop,"cnk:bone_meal_crop/switch");}finally{p.removeScoreboardTag("cnk.bonemeal_crop");}check((int)age.invoke(tomatoes,crop)==4&&p.getInventory().getItemInMainHand().getAmount()==3,"Normal ripe bonemeal click harvests like FD default-block use without consuming bonemeal");var tomato=(ItemStack)get.invoke(plugin,"cnk:tomato");int harvested=drops(root.getLocation()).stream().filter(e->e.getItemStack().isSimilar(tomato)).mapToInt(e->e.getItemStack().getAmount()).sum();check(harvested>=1&&harvested<=2,"Source ripe harvest yields one or two canonical tomatoes");clearDrops(root.getLocation());
        var originalRope=(ItemStack)get.invoke(plugin,"farmstead_feast:rope");originalRope.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Garden Twine"));for(int i=1;i<=4;i++)restore.invoke(ropes,root.getRelative(0,i,0),originalRope);setAge.invoke(tomatoes,crop,7);randomTick.invoke(tomatoes,crop,random);var upper=(org.bukkit.entity.ItemDisplay)cropAt.invoke(tomatoes,root.getRelative(BlockFace.UP));check(upper!=null&&upper.getScoreboardTags().contains("farmstead_feast.tomato_on_rope")&&(int)age.invoke(tomatoes,upper)==4,"Ripe crop climbs source rope into fruit-stage0 hanging tomato");
        climb.invoke(tomatoes,upper);var upper2=(org.bukkit.entity.ItemDisplay)cropAt.invoke(tomatoes,root.getRelative(0,2,0));check(upper2!=null,"Hanging tomato climbs the next rope");climb.invoke(tomatoes,upper2);var upper3=(org.bukkit.entity.ItemDisplay)cropAt.invoke(tomatoes,root.getRelative(0,3,0));check(upper3!=null,"Current source permits a third hanging section above the distinct base crop");climb.invoke(tomatoes,upper3);check(cropAt.invoke(tomatoes,root.getRelative(0,4,0))==null&&root.getRelative(0,4,0).getType()==Material.VINE,"Source same-block height check stops at three consecutive hanging sections");
        setAge.invoke(tomatoes,crop,7);setAge.invoke(tomatoes,upper,7);setAge.invoke(tomatoes,upper2,4);check((boolean)boost.invoke(tomatoes,root)&&(int)age.invoke(tomatoes,upper2)>=5,"Ripe root bonemeal propagates to the source-valid unripe upper section");
        var advancement=Bukkit.getAdvancement(new NamespacedKey("farmstead_feast","main/harvest_ropelogged_tomato"));check(advancement!=null,"Source rope-harvest advancement exists");var progress=p.getAdvancementProgress(advancement);for(var criterion:progress.getAwardedCriteria())progress.revokeCriteria(criterion);setAge.invoke(tomatoes,upper,7);p.addScoreboardTag("cnk.interact_crop");try{function.accept(upper,"cnk:crops/tomato/interact");}finally{p.removeScoreboardTag("cnk.interact_crop");}check(progress.isDone()&&(int)age.invoke(tomatoes,upper)==4,"Successful player rope harvest awards original FD milestone and resets fruit stage0");clearDrops(root.getLocation());
        clearDrops(root.getLocation());setAge.invoke(tomatoes,upper,6);p.addScoreboardTag("cnk.scythe_use");var fortuneTool=new ItemStack(Material.DIAMOND_HOE);fortuneTool.addUnsafeEnchantment(Enchantment.FORTUNE,3);p.getInventory().setItemInMainHand(fortuneTool);try{function.accept(upper,"cnk:scythe/cnk_crop/check");check(upper.isValid()&&(int)age.invoke(tomatoes,upper)==6&&drops(root.getLocation()).isEmpty(),"Scythe preserves immature hanging tomatoes without drops");setAge.invoke(tomatoes,upper,7);function.accept(upper,"cnk:scythe/cnk_crop/check");}finally{p.removeScoreboardTag("cnk.scythe_use");}check(upper.isValid()&&(int)age.invoke(tomatoes,upper)==4,"Scythe automatically replants the canonical hanging section without removing its rope");int fruitCount=drops(root.getLocation()).stream().filter(e->e.getItemStack().isSimilar(tomato)).mapToInt(e->e.getItemStack().getAmount()).sum();check(fruitCount>=1&&fruitCount<=5,"Hanging scythe harvest retains source uniform Fortune bonus");check(drops(root.getLocation()).stream().noneMatch(e->org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(e.getItemStack()).getOrDefault(net.minecraft.core.component.DataComponents.CUSTOM_DATA,net.minecraft.world.item.component.CustomData.EMPTY).copyTag().getCompoundOrEmpty("cnk").getCompoundOrEmpty("ingredient").getStringOr("type","").equals("tomato_seeds")),"Hanging scythe harvest cannot create extra tomato seeds");clearDrops(root.getLocation());
        var natives=(Map<?,?>)field(tomatoes,"crops");for(var entity:List.of(crop,upper,upper2,upper3))check(natives.containsKey(entity.getUniqueId()),"All trellis sections remain canonical tracked crop displays");
        for(var entity:List.of(upper3,upper2,upper)){setAge.invoke(tomatoes,entity,7);var block=entity.getLocation().getBlock();function.accept(entity,"cnk:crops/tomato/break");check(!entity.isValid()&&block.getType()==Material.VINE,"Broken hanging crop restores source rope");var crates=field(plugin,"crates");var shown=crates.getClass().getDeclaredMethod("display",org.bukkit.block.Block.class);shown.setAccessible(true);var anchor=(org.bukkit.entity.ItemDisplay)shown.invoke(crates,block);var item=crates.getClass().getDeclaredMethod("original",org.bukkit.entity.ItemDisplay.class);item.setAccessible(true);check(((ItemStack)item.invoke(crates,anchor)).isSimilar(originalRope),"Restored rope preserves original custom name/components");p.breakBlock(block);clearDrops(block.getLocation());}
        p.addScoreboardTag("cnk.scythe_use");try{setAge.invoke(tomatoes,crop,6);function.accept(crop,"cnk:scythe/cnk_crop/check");check(crop.isValid()&&(int)age.invoke(tomatoes,crop)==6,"Scythe preserves immature canonical base tomatoes");setAge.invoke(tomatoes,crop,7);function.accept(crop,"cnk:scythe/cnk_crop/check");check(!crop.isValid(),"Mature base scythe removes the harvested display");crop=(org.bukkit.entity.ItemDisplay)cropAt.invoke(tomatoes,root);check(crop!=null&&(int)age.invoke(tomatoes,crop)==0,"Base scythe replants the same canonical seed at budding stage0");}finally{p.removeScoreboardTag("cnk.scythe_use");}clearDrops(root.getLocation());
        function.accept(crop,"cnk:crops/tomato/break");check(!crop.isValid()&&root.getType()==Material.AIR,"Ordinary tomato root breaks without creating an unearned rope");clearDrops(root.getLocation());p.breakBlock(root.getRelative(0,4,0));clearDrops(root.getRelative(0,4,0).getLocation());for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++)floor.getRelative(x,0,z).setType(Material.AIR,false);p.getInventory().clear();player.setShiftKeyDown(false);
    }
    void ropeChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var identity=plugin.getClass().getDeclaredMethod("identity",ItemStack.class);identity.setAccessible(true);check(identity.invoke(plugin,(Object)null).equals("minecraft:air")&&identity.invoke(plugin,new ItemStack(Material.AIR)).equals("minecraft:air"),"Shared item identity accepts native empty-hand event payloads");var ropes=field(plugin,"ropes");var blocks=field(plugin,"crates");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var kind=blocks.getClass().getDeclaredMethod("kind",org.bukkit.block.Block.class);kind.setAccessible(true);var display=blocks.getClass().getDeclaredMethod("display",org.bukkit.block.Block.class);display.setAccessible(true);var properties=ropes.getClass().getDeclaredMethod("properties",org.bukkit.block.Block.class);properties.setAccessible(true);var ring=ropes.getClass().getDeclaredMethod("ring",org.bukkit.block.Block.class);ring.setAccessible(true);var bounce=ropes.getClass().getDeclaredMethod("bounce");bounce.setAccessible(true);var world=player.getBukkitEntity().getWorld();var p=player.getBukkitEntity();var base=world.getBlockAt(20,140,20);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.setShiftKeyDown(false);player.setXRot(0);player.setYRot(0);
        for(String name:List.of("rope","rope_fence","rope_fence_gate","safety_net"))for(boolean water:List.of(false,true))for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
            base.setType(Material.STONE,false);var target=base.getRelative(face);target.setType(water?Material.WATER:Material.AIR,false);clearDrops(target.getLocation());var item=(ItemStack)get.invoke(plugin,"farmstead_feast:"+name);item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Named rope family"));
            denyPlacement=true;try{placeTatami(player,base,face,item);}finally{denyPlacement=false;}check(kind.invoke(blocks,target)==null&&target.getType()==(water?Material.WATER:Material.AIR)&&p.getInventory().getItemInMainHand().getAmount()==2,"Protected placement rolls back block/fluid/item "+name+face+water);
            placeTatami(player,base,face,item);check(name.equals(kind.invoke(blocks,target))&&p.getInventory().getItemInMainHand().getAmount()==1,"Native face placement consumes one "+name+face+water);check(!(target.getBlockData() instanceof org.bukkit.block.data.Waterlogged wet)||wet.isWaterlogged()==water,"Source waterlogging "+name+face+water);var anchor=(org.bukkit.entity.ItemDisplay)display.invoke(blocks,target);check(anchor!=null&&!anchor.getPassengers().isEmpty(),"Original multipart model has selectable interaction "+name);
            check(player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(target.getX(),target.getY(),target.getZ())),"Native player break succeeds "+name);check(!anchor.isValid()&&drops(target.getLocation()).stream().filter(e->e.getItemStack().isSimilar(item)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"One original named canonical drop "+name);check(target.getType()==(water&&!name.equals("rope_fence_gate")?Material.WATER:Material.AIR),"Breaking returns only source retained water "+name);clearDrops(target.getLocation());target.setType(Material.AIR,false);
        }
        base.setType(Material.STONE,false);var root=base.getRelative(BlockFace.UP);var rope=(ItemStack)get.invoke(plugin,"farmstead_feast:rope");var north=root.getRelative(BlockFace.NORTH);var east=root.getRelative(BlockFace.EAST);north.setType(Material.STONE,false);east.setType(Material.GLASS_PANE,false);
        placeTatami(player,base,BlockFace.UP,rope);var values=(Map<String,String>)properties.invoke(ropes,root);check(values.get("north").equals("false")&&values.get("east").equals("true"),"Vertical rope placement ties panes but does not tie ordinary solid sides");p.breakBlock(root);clearDrops(root.getLocation());placeTatami(player,north,BlockFace.SOUTH,rope);values=(Map<String,String>)properties.invoke(ropes,root);check(values.get("north").equals("true"),"Horizontal rope placement retains source sturdy-side tie");Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockPhysicsEvent(root,root.getBlockData(),north));check(((Map<String,String>)properties.invoke(ropes,root)).get("north").equals("false"),"Neighbor update uses source rope/wall tie rule");p.breakBlock(root);clearDrops(root.getLocation());north.setType(Material.AIR,false);east.setType(Material.AIR,false);
        var gate=(ItemStack)get.invoke(plugin,"farmstead_feast:rope_fence_gate");placeTatami(player,base,BlockFace.UP,gate);var gateData=(org.bukkit.block.data.type.Gate)root.getBlockData();boolean wasOpen=gateData.isOpen();p.getInventory().setItemInMainHand(new ItemStack(Material.AIR));var gateEvent=new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),root,BlockFace.NORTH,EquipmentSlot.HAND);Bukkit.getPluginManager().callEvent(gateEvent);check(((org.bukkit.block.data.type.Gate)root.getBlockData()).isOpen()!=wasOpen,"Owned gate toggles through protected native block-interaction event");var power=new org.bukkit.event.block.BlockRedstoneEvent(root,0,15);Bukkit.getPluginManager().callEvent(power);check(((org.bukkit.block.data.type.Gate)root.getBlockData()).isOpen()&&((org.bukkit.block.data.type.Gate)root.getBlockData()).isPowered(),"Rope gate opens and records redstone power");Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockRedstoneEvent(root,15,0));check(!((org.bukkit.block.data.type.Gate)root.getBlockData()).isOpen()&&!((org.bukkit.block.data.type.Gate)root.getBlockData()).isPowered(),"Rope gate closes when power disappears");p.breakBlock(root);clearDrops(root.getLocation());
        player.setGameMode(net.minecraft.world.level.GameType.ADVENTURE);placeTatami(player,base,BlockFace.UP,rope);check(kind.invoke(blocks,root)==null&&p.getInventory().getItemInMainHand().getAmount()==2,"Adventure placement requires native can-place permission");player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        placeTatami(player,base,BlockFace.UP,rope);var one=root.getRelative(BlockFace.DOWN);base.setType(Material.AIR,false);one.getRelative(BlockFace.DOWN).setType(Material.AIR,false);placeTatami(player,root,BlockFace.NORTH,rope);check("rope".equals(kind.invoke(blocks,one)),"Non-sneaking spool extends downward regardless of clicked face");placeTatami(player,root,BlockFace.NORTH,rope);var bottom=one.getRelative(BlockFace.DOWN);check("rope".equals(kind.invoke(blocks,bottom)),"Spooling scans to bottom of entire consecutive rope");
        p.getInventory().clear();player.setShiftKeyDown(true);var reel=ropes.getClass().getDeclaredMethod("reel",org.bukkit.block.Block.class,org.bukkit.entity.Player.class);reel.setAccessible(true);denyBreaking=true;try{reel.invoke(ropes,root,p);}finally{denyBreaking=false;}check("rope".equals(kind.invoke(blocks,bottom))&&!p.getInventory().contains(Material.CHISELED_BOOKSHELF),"Protected reeling retains rope and awards no item");reel.invoke(ropes,root,p);check(kind.invoke(blocks,bottom)==null&&"rope".equals(kind.invoke(blocks,root))&&p.getInventory().containsAtLeast(rope,1),"Reeling removes bottom only and returns one canonical rope");
        var side=root.getRelative(BlockFace.EAST);side.setType(Material.AIR,false);placeTatami(player,root,BlockFace.EAST,rope);check("rope".equals(kind.invoke(blocks,side)),"Sneak placement extends along the clicked face");player.setShiftKeyDown(false);var bell=root.getRelative(BlockFace.UP);bell.setType(Material.BELL,false);check((boolean)ring.invoke(ropes,one),"Consecutive rope rings native bell above");bell.setType(Material.STONE,false);check(!(boolean)ring.invoke(ropes,one),"Rope bell scan stops at non-rope obstruction");bell.setType(Material.AIR,false);for(var block:List.of(root,one,side)){p.breakBlock(block);clearDrops(block.getLocation());}
        base.setType(Material.STONE,false);var netItem=(ItemStack)get.invoke(plugin,"farmstead_feast:safety_net");placeTatami(player,base,BlockFace.UP,netItem);var platform=base.getRelative(BlockFace.UP);
        for(boolean living:List.of(false,true)){
            org.bukkit.entity.Entity entity=living?world.spawn(platform.getLocation().add(.5,3,.5),org.bukkit.entity.Pig.class):world.dropItem(platform.getLocation().add(.5,3,.5),new ItemStack(Material.DIAMOND));if(entity instanceof org.bukkit.entity.Mob mob)mob.setAware(false);entity.setVelocity(new org.bukkit.util.Vector(0,-.7,0));var nativeEntity=((org.bukkit.craftbukkit.entity.CraftEntity)entity).getHandle();boolean landed=false;
            for(int tick=0;tick<30;tick++){bounce.invoke(ropes);double before=entity.getVelocity().getY();nativeEntity.tick();if(entity.isOnGround()){bounce.invoke(ropes);double expected=-(before-(living?0:nativeEntity.getGravity()))*(living?.6:.8);check(Math.abs(entity.getVelocity().getY()-expected)<.0001,"Native landing keeps source "+(living?"0.6 living":"0.8 nonliving")+" bounce factor expected="+expected+" actual="+entity.getVelocity().getY());landed=true;break;}}
            check(landed,"Actual falling entity lands on safety-net carrier living="+living+" position="+entity.getLocation()+" velocity="+entity.getVelocity()+" platform="+platform.getBlockData());if(entity instanceof org.bukkit.entity.LivingEntity creature)check(creature.getHealth()==creature.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue(),"Safety net suppresses normal fall damage");entity.remove();
        }
        var sneaking=world.spawn(platform.getLocation().add(.5,3,.5),org.bukkit.entity.Pig.class);sneaking.setAware(false);sneaking.setVelocity(new org.bukkit.util.Vector(0,-.7,0));sneaking.setFallDistance(8);var nativeSneaking=((org.bukkit.craftbukkit.entity.CraftEntity)sneaking).getHandle();nativeSneaking.setShiftKeyDown(true);boolean stopped=false;for(int tick=0;tick<30;tick++){bounce.invoke(ropes);nativeSneaking.tick();if(sneaking.isOnGround()){bounce.invoke(ropes);stopped=true;break;}}check(stopped&&sneaking.getVelocity().getY()<=0&&sneaking.getHealth()<10,"Sneaking suppresses bounce and retains ordinary fall damage");sneaking.remove();
        var piston=platform.getRelative(BlockFace.WEST);piston.setType(Material.PISTON,false);var pistonData=(org.bukkit.block.data.Directional)piston.getBlockData();pistonData.setFacing(BlockFace.EAST);piston.setBlockData(pistonData,false);var move=net.minecraft.world.level.block.piston.PistonBaseBlock.class.getDeclaredMethod("moveBlocks",net.minecraft.world.level.Level.class,net.minecraft.core.BlockPos.class,net.minecraft.core.Direction.class,boolean.class);move.setAccessible(true);check(!(boolean)move.invoke(net.minecraft.world.level.block.Blocks.PISTON,((org.bukkit.craftbukkit.CraftWorld)world).getHandle(),new net.minecraft.core.BlockPos(piston.getX(),piston.getY(),piston.getZ()),net.minecraft.core.Direction.EAST,true)&&"safety_net".equals(kind.invoke(blocks,platform)),"Documented net carrier rejects piston movement without leaking a native slab");piston.setType(Material.AIR,false);
        p.breakBlock(platform);clearDrops(platform.getLocation());base.setType(Material.AIR,false);p.getInventory().clear();player.setShiftKeyDown(false);player.setXRot(0);
    }
    void backstabbingChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var type=plugin.getClass().getClassLoader().loadClass("io.farmsteadfeast.Backstabbing");var constructor=type.getDeclaredConstructor();constructor.setAccessible(true);var listener=constructor.newInstance();var choose=type.getDeclaredMethod("choices",org.bukkit.entity.Player.class,ItemStack.class,int.class,int.class,net.minecraft.util.RandomSource.class);choose.setAccessible(true);var behind=type.getDeclaredMethod("behind",net.minecraft.world.phys.Vec3.class,net.minecraft.world.phys.Vec3.class,net.minecraft.world.phys.Vec3.class);behind.setAccessible(true);
        var enchant=Registry.ENCHANTMENT.get(new NamespacedKey("farmstead_feast","backstabbing"));check(enchant!=null&&enchant.getMaxLevel()==3,"Native Backstabbing registry has all source levels");var p=player.getBukkitEntity();var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var knife=(ItemStack)get.invoke(plugin,"cnk:diamond_knife");var table=p.getWorld().getBlockAt(14,110,14);table.setType(Material.ENCHANTING_TABLE,false);
        var generated=type.getDeclaredMethod("generated",ItemStack.class);generated.setAccessible(true);
        for(boolean canonical:new boolean[]{false,true}){var item=canonical?knife.clone():new ItemStack(Material.DIAMOND_SWORD);item.addUnsafeEnchantment(enchant,3);item.addUnsafeEnchantment(Enchantment.SHARPNESS,4);item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Generated weapon"));var filtered=(ItemStack)generated.invoke(listener,item);check(filtered.getEnchantmentLevel(enchant)==(canonical?3:0),"Generated equipment permits Backstabbing only on canonical knives");check(filtered.getEnchantmentLevel(Enchantment.SHARPNESS)==4&&filtered.getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME).equals(item.getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME)),"Generated equipment filter preserves other enchantments and names");check(item.getEnchantmentLevel(enchant)==3,"Generated equipment filtering does not mutate the source stack");}
        for(int x=-2;x<=2;x++)for(int z=-2;z<=2;z++)if(Math.abs(x)==2||Math.abs(z)==2)for(int y=0;y<2;y++)table.getRelative(x,y,z).setType(Material.BOOKSHELF,false);
        var view=p.openEnchanting(table.getLocation(),true);check(view!=null&&player.containerMenu instanceof net.minecraft.world.inventory.EnchantmentMenu,"Actual native enchanting menu opens");var menu=(net.minecraft.world.inventory.EnchantmentMenu)player.containerMenu;int seed=-1;boolean book=false;
        for(int i=0;i<256;i++){
            menu.setEnchantmentSeed(i);var options=(List<net.minecraft.world.item.enchantment.EnchantmentInstance>)choose.invoke(listener,p,knife,2,30,net.minecraft.util.RandomSource.create());
            check(options.stream().noneMatch(e->e.enchantment().unwrapKey().orElseThrow().identifier().toString().equals("minecraft:sweeping_edge")),"Knife candidate list excludes Sweeping Edge seed"+i);
            if(seed<0&&options.stream().anyMatch(e->e.enchantment().unwrapKey().orElseThrow().identifier().toString().equals("farmstead_feast:backstabbing")))seed=i;
            var sword=(List<net.minecraft.world.item.enchantment.EnchantmentInstance>)choose.invoke(listener,p,new ItemStack(Material.DIAMOND_SWORD),2,30,net.minecraft.util.RandomSource.create());check(sword.stream().noneMatch(e->e.enchantment().unwrapKey().orElseThrow().identifier().toString().equals("farmstead_feast:backstabbing")),"Ordinary sword candidates exclude Backstabbing seed"+i);
            var books=(List<net.minecraft.world.item.enchantment.EnchantmentInstance>)choose.invoke(listener,p,new ItemStack(Material.BOOK),2,30,net.minecraft.util.RandomSource.create());book|=books.stream().anyMatch(e->e.enchantment().unwrapKey().orElseThrow().identifier().toString().equals("farmstead_feast:backstabbing"));
        }
        check(seed>=0&&book,"Source non-treasure table acquisition works on knives and books");menu.setEnchantmentSeed(seed);view.getTopInventory().setItem(1,new ItemStack(Material.LAPIS_LAZULI,64));view.getTopInventory().setItem(0,knife);p.setLevel(100);check(menu.costs[2]==30,"Native table preserves thirty-level offer");check(menu.clickMenuButton(player,2),"Actual native enchant button accepts canonical knife");var enchanted=view.getTopInventory().getItem(0);check(enchanted!=null&&enchanted.getEnchantmentLevel(enchant)>0&&!enchanted.containsEnchantment(Enchantment.SWEEPING_EDGE),"Actual native result includes selected Backstabbing and retains exclusions");check(p.getLevel()==97&&view.getTopInventory().getItem(1).getAmount()==61,"Native enchantment consumes three levels and three lapis");p.closeInventory();
        var anvilView=p.openAnvil(table.getLocation(),true);check(player.containerMenu instanceof net.minecraft.world.inventory.AnvilMenu,"Actual native anvil opens");var anvil=(net.minecraft.world.inventory.AnvilMenu)player.containerMenu;
        var bookItem=new ItemStack(Material.ENCHANTED_BOOK);var bookMeta=(org.bukkit.inventory.meta.EnchantmentStorageMeta)bookItem.getItemMeta();bookMeta.addStoredEnchant(enchant,3,true);bookItem.setItemMeta(bookMeta);anvilView.getTopInventory().setItem(0,knife);anvilView.getTopInventory().setItem(1,bookItem);check(anvilView.getTopInventory().getItem(2)!=null&&anvilView.getTopInventory().getItem(2).getEnchantmentLevel(enchant)==3&&anvil.getCost()==3,"Native anvil applies Backstabbing III to canonical knife at source book cost");
        anvilView.getTopInventory().setItem(0,new ItemStack(Material.DIAMOND_SWORD));check(anvilView.getTopInventory().getItem(2)==null,"Ordinary sword rejects a Backstabbing-only book without consuming it");check(anvilView.getTopInventory().getItem(1).isSimilar(bookItem),"Rejected anvil leaves original book intact");
        bookMeta.addStoredEnchant(Enchantment.SHARPNESS,1,true);bookItem.setItemMeta(bookMeta);anvilView.getTopInventory().setItem(1,bookItem);var validSword=anvilView.getTopInventory().getItem(2);check(validSword!=null&&validSword.getEnchantmentLevel(Enchantment.SHARPNESS)==1&&!validSword.containsEnchantment(enchant)&&anvil.getCost()==1,"Mixed enchantment book keeps valid sword enchantments and exact native price");
        var sweepingBook=new ItemStack(Material.ENCHANTED_BOOK);var sweepingMeta=(org.bukkit.inventory.meta.EnchantmentStorageMeta)sweepingBook.getItemMeta();sweepingMeta.addStoredEnchant(Enchantment.SWEEPING_EDGE,3,true);sweepingBook.setItemMeta(sweepingMeta);anvilView.getTopInventory().setItem(0,knife);anvilView.getTopInventory().setItem(1,sweepingBook);check(anvilView.getTopInventory().getItem(2)==null,"Canonical knives reject Sweeping Edge through native anvil");
        anvilView.getTopInventory().setItem(1,bookItem);check(anvilView.getTopInventory().getItem(2).getEnchantmentLevel(enchant)==3&&anvil.getCost()==4,"Knife accepts both compatible book enchantments with native costs");p.setLevel(100);anvil.setCarried(net.minecraft.world.item.ItemStack.EMPTY);anvil.clicked(2,0,net.minecraft.world.inventory.ContainerInput.PICKUP,player);check(anvil.getCarried().getEnchantments().entrySet().stream().anyMatch(e->e.getKey().unwrapKey().orElseThrow().identifier().toString().equals("farmstead_feast:backstabbing"))&&anvilView.getTopInventory().getItem(0)==null&&anvilView.getTopInventory().getItem(1)==null&&p.getLevel()==96,"Actual anvil take returns enchanted knife and consumes one book/four levels");anvil.setCarried(net.minecraft.world.item.ItemStack.EMPTY);p.closeInventory();
        var origin=net.minecraft.world.phys.Vec3.ZERO;var forward=new net.minecraft.world.phys.Vec3(0,0,1);check((boolean)behind.invoke(null,origin,forward,new net.minecraft.world.phys.Vec3(0,0,-2)),"Backstabbing accepts directly behind");check(!(boolean)behind.invoke(null,origin,forward,new net.minecraft.world.phys.Vec3(2,0,0)),"Backstabbing rejects side");check(!(boolean)behind.invoke(null,origin,forward,new net.minecraft.world.phys.Vec3(0,4,-2)),"Backstabbing preserves source vertical normalization");check(!(boolean)behind.invoke(null,origin,forward,null),"Backstabbing rejects damage without a source position");
        var victim=p.getWorld().spawn(table.getLocation().add(0,3,0),org.bukkit.entity.Pig.class);victim.setAI(false);victim.setRotation(0,0);p.teleport(victim.getLocation().add(0,0,-2));
        for(int level=1;level<=3;level++){var weapon=knife.clone();weapon.addUnsafeEnchantment(enchant,level);p.getInventory().setItemInMainHand(weapon);victim.setNoDamageTicks(0);victim.setHealth(10);victim.damage(2,p);check(Math.abs(victim.getHealth()-(10-2*(1.2f+level*.2f)))<.0001,"Native incoming damage uses source Backstabbing multiplier level"+level);}
        victim.setNoDamageTicks(0);victim.setHealth(10);var sword=new ItemStack(Material.DIAMOND_SWORD);sword.addUnsafeEnchantment(enchant,3);p.getInventory().setItemInMainHand(sword);victim.damage(2,p);check(Math.abs(victim.getHealth()-8)<.0001,"Non-knife carrier cannot activate knife enchantment");victim.remove();p.getInventory().clear();table.setType(Material.AIR,false);for(int x=-2;x<=2;x++)for(int z=-2;z<=2;z++)if(Math.abs(x)==2||Math.abs(z)==2)for(int y=0;y<2;y++)table.getRelative(x,y,z).setType(Material.AIR,false);
    }
    void trailsTalesChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var tomatoes=field(plugin,"tomatoes");var cropAt=tomatoes.getClass().getDeclaredMethod("crop",org.bukkit.block.Block.class);cropAt.setAccessible(true);var setAge=tomatoes.getClass().getDeclaredMethod("setAge",org.bukkit.entity.ItemDisplay.class,int.class);setAge.setAccessible(true);var age=tomatoes.getClass().getDeclaredMethod("age",org.bukkit.entity.ItemDisplay.class);age.setAccessible(true);var climb=tomatoes.getClass().getDeclaredMethod("climb",org.bukkit.entity.ItemDisplay.class);climb.setAccessible(true);var ropes=field(plugin,"ropes");var restore=ropes.getClass().getDeclaredMethod("restore",org.bukkit.block.Block.class,ItemStack.class);restore.setAccessible(true);var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var world=player.getBukkitEntity().getWorld();var soil=world.getBlockAt(28,180,28);soil.setType(Material.FARMLAND,false);var at=soil.getRelative(BlockFace.UP);at.setType(Material.AIR,false);var source=server.createCommandSourceStack().withSuppressedOutput();server.getCommands().performPrefixedCommand(source,"execute in "+world.getKey()+" positioned "+at.getX()+" "+at.getY()+" "+at.getZ()+" run function farmstead_feast:trails_tales/seeds/place");var crop=(org.bukkit.entity.ItemDisplay)cropAt.invoke(tomatoes,at);check(crop!=null&&crop.getScoreboardTags().contains("farmstead_feast.lantern_crop"),"Lantern seeds reuse the tracked tomato lifecycle with a distinct identity");
        check(crop.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().equals("farmstead_feast:lantern_fruit_crop"),"Lantern crop uses original lantern artwork");
        setAge.invoke(tomatoes,crop,7);clearDrops(at.getLocation());server.getCommands().performPrefixedCommand(source,"execute as "+crop.getUniqueId()+" at @s run function cnk:crops/tomato/interact");check((int)age.invoke(tomatoes,crop)==4,"Lantern harvest resets to fruiting stage without replacing the plant");var fruit=(ItemStack)get.invoke(plugin,"farmstead_feast:lantern_fruit");check(drops(at.getLocation()).stream().filter(e->e.getItemStack().isSimilar(fruit)).mapToInt(e->e.getItemStack().getAmount()).sum()>=1,"Lantern harvest produces its own fruit, not tomatoes");clearDrops(at.getLocation());
        var above=at.getRelative(BlockFace.UP);above.setType(Material.AIR,false);restore.invoke(ropes,above,get.invoke(plugin,"farmstead_feast:rope"));climb.invoke(tomatoes,crop);var upper=(org.bukkit.entity.ItemDisplay)cropAt.invoke(tomatoes,above);check(upper!=null&&upper.getScoreboardTags().contains("farmstead_feast.lantern_crop"),"Rope climbing preserves lantern identity in the shared scheduler");
        for(var shown:List.of(upper,crop))server.getCommands().performPrefixedCommand(source,"execute as "+shown.getUniqueId()+" at @s run function cnk:crops/tomato/break");clearDrops(at.getLocation());
    }

    void canvasSignChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var signs=field(plugin,"canvasSigns");var definitions=(JsonObject)field(signs,"definitions");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var render=signs.getClass().getDeclaredMethod("render",org.bukkit.block.Block.class);render.setAccessible(true);var tick=signs.getClass().getDeclaredMethod("tick");tick.setAccessible(true);var world=player.getBukkitEntity().getWorld();var base=world.getBlockAt(18,96,18);var p=player.getBukkitEntity();player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.setShiftKeyDown(false);
        for(var entry:definitions.entrySet()){
            String name=entry.getKey();boolean hanging=entry.getValue().getAsJsonObject().get("hanging").getAsBoolean(),dark=entry.getValue().getAsJsonObject().get("dark").getAsBoolean();var item=(ItemStack)get.invoke(plugin,"farmstead_feast:"+name);item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Pantry Label"));check(item.getMaxStackSize()==64,"Canvas signs retain original FD stack size64 "+name);
            for(var face:List.of(hanging?BlockFace.DOWN:BlockFace.UP,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
                base.setType(Material.STONE,false);var target=base.getRelative(face);target.setType(Material.AIR,false);clearDrops(target.getLocation());player.setYRot(0);player.setXRot(0);placeTatami(player,base,face,item);
                check(target.getState() instanceof org.bukkit.block.Sign,"Native source sign placement "+name+" "+face);check(p.getInventory().getItemInMainHand().getAmount()==1,"Sign placement consumes one "+name+" "+face);
                var sign=(org.bukkit.block.Sign)target.getState();check(name.equals(sign.getPersistentDataContainer().get(new NamespacedKey(plugin,"canvas_sign_kind"),org.bukkit.persistence.PersistentDataType.STRING)),"Sign tile owns canonical identity "+name);
                check(sign.getSide(org.bukkit.block.sign.Side.FRONT).getColor()==(dark?DyeColor.WHITE:DyeColor.BLACK),"Original dark-background front text default "+name);check(sign.getSide(org.bukkit.block.sign.Side.BACK).getColor()==(dark&&hanging?DyeColor.WHITE:DyeColor.BLACK),"Original sign back text default "+name);
                var id=sign.getPersistentDataContainer().get(new NamespacedKey(plugin,"canvas_sign_display"),org.bukkit.persistence.PersistentDataType.STRING);var display=(org.bukkit.entity.ItemDisplay)world.getEntity(UUID.fromString(id));check(display!=null&&display.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().startsWith("farmstead_feast:"+name+"_"),"Canvas sign uses original model/texture variant "+name+" "+face);
                var data=((org.bukkit.craftbukkit.block.data.CraftBlockData)target.getBlockData()).getState();
                for(int turn=0;turn<(target.getBlockData() instanceof org.bukkit.block.data.Directional?1:16);turn++){
                    var pose=data.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.ROTATION_16)?data.setValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.ROTATION_16,turn):data;
                    target.setBlockData(org.bukkit.craftbukkit.block.data.CraftBlockData.createData(pose),false);render.invoke(signs,target);
                    float nativeYaw=((net.minecraft.world.level.block.SignBlock)pose.getBlock()).getYRotationDegrees(pose);
                    var actual=new org.joml.Quaternionf().rotationY((float)Math.toRadians(-display.getYaw())).rotateY((float)Math.PI);var expected=new org.joml.Quaternionf().rotationY((float)Math.toRadians(-nativeYaw));
                    check(Math.abs(Math.abs(actual.dot(expected))-1)<.001,"Canvas plane and front align with native text "+name+" "+face+" turn="+turn);
                }
                target.setBlockData(org.bukkit.craftbukkit.block.data.CraftBlockData.createData(data),false);render.invoke(signs,target);
                var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var pos=new net.minecraft.core.BlockPos(target.getX(),target.getY(),target.getZ());var nativeSign=(net.minecraft.world.level.block.entity.SignBlockEntity)level.getBlockEntity(pos);check(nativeSign.getMaxTextLineWidth()==(hanging?60:90)&&nativeSign.getTextLineHeight()==(hanging?9:10),"Canvas sign retains source text capacity");
                nativeSign.setAllowedPlayerEditor(player.getUUID());nativeSign.updateSignText(player,net.minecraft.world.level.block.entity.SignTextSlot.FRONT,List.of(net.minecraft.server.network.FilteredText.passThrough("Foraged"),net.minecraft.server.network.FilteredText.passThrough("Mushrooms"),net.minecraft.server.network.FilteredText.passThrough("Line three"),net.minecraft.server.network.FilteredText.passThrough("Line four")));check(((org.bukkit.block.Sign)target.getState()).getSide(org.bukkit.block.sign.Side.FRONT).getLine(0).equals("Foraged"),"Real native sign editing updates text "+name);
                Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.ChunkLoadEvent(target.getChunk(),false));render.invoke(signs,target);check(((org.bukkit.block.Sign)target.getState()).getSide(org.bukkit.block.sign.Side.FRONT).getLine(1).equals("Mushrooms")&&world.getEntity(UUID.fromString(id))==display,"Sign text/display identity survive reload reconciliation");
                player.gameMode.destroyBlock(pos);tick.invoke(signs);check(target.isEmpty()&&drops(target.getLocation()).stream().filter(entity->entity.getItemStack().isSimilar(item)).mapToInt(entity->entity.getItemStack().getAmount()).sum()==1,"Sign breaks into one named canonical item "+name+" "+face);check(!display.isValid(),"Removed canvas sign does not retain a display");clearDrops(target.getLocation());
            }
        }
        base.setType(Material.STONE,false);var target=base.getRelative(BlockFace.UP);var item=(ItemStack)get.invoke(plugin,"farmstead_feast:black_canvas_sign");player.setXRot(0);player.setYRot(180);placeTatami(player,base,BlockFace.UP,item);var data=(org.bukkit.block.data.type.Sign)target.getBlockData();data.setRotation(BlockFace.SOUTH);target.setBlockData(data,false);player.setPos(target.getX()+.5,target.getY(),target.getZ()+2.5);player.setXRot(0);player.setYRot(180);var at=new net.minecraft.core.BlockPos(target.getX(),target.getY(),target.getZ());var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var nativeSign=(net.minecraft.world.level.block.entity.SignBlockEntity)level.getBlockEntity(at);nativeSign.setAllowedPlayerEditor(player.getUUID());nativeSign.updateSignText(player,net.minecraft.world.level.block.entity.SignTextSlot.FRONT,List.of(net.minecraft.server.network.FilteredText.passThrough("Bright canvas"),net.minecraft.server.network.FilteredText.passThrough("Native writing"),net.minecraft.server.network.FilteredText.passThrough(""),net.minecraft.server.network.FilteredText.passThrough("")));nativeSign.setAllowedPlayerEditor(null);
        var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(target.getX()+.5,target.getY()+.8,target.getZ()+1),net.minecraft.core.Direction.SOUTH,at,false);
        for(var tool:List.of(Material.RED_DYE,Material.GLOW_INK_SAC,Material.INK_SAC,Material.HONEYCOMB)){
            p.getInventory().setItemInMainHand(new ItemStack(tool,2));player.gameMode.useItemOn(player,level,player.getMainHandItem(),net.minecraft.world.InteractionHand.MAIN_HAND,hit);var sign=(org.bukkit.block.Sign)target.getState();
            check(switch(tool){case RED_DYE->sign.getSide(org.bukkit.block.sign.Side.FRONT).getColor()==DyeColor.RED;case GLOW_INK_SAC->sign.getSide(org.bukkit.block.sign.Side.FRONT).isGlowingText();case INK_SAC->!sign.getSide(org.bukkit.block.sign.Side.FRONT).isGlowingText();default->sign.isWaxed();},"Native canvas sign interaction "+tool);check(p.getInventory().getItemInMainHand().getAmount()==1,"Canvas sign interaction consumes one "+tool);
        }
        nativeSign=(net.minecraft.world.level.block.entity.SignBlockEntity)level.getBlockEntity(at);check(nativeSign.isWaxed()&&nativeSign.getText(net.minecraft.world.level.block.entity.SignTextSlot.FRONT).getColor()==net.minecraft.world.item.DyeColor.RED,"Fresh native sign before control pick retains wax/color");var nativePick=new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.SPRUCE_SIGN);var output=net.minecraft.world.level.storage.TagValueOutput.createWrappingWithContext(net.minecraft.util.ProblemReporter.DISCARDING,player.registryAccess(),nativeSign.saveWithoutMetadata(player.registryAccess()));net.minecraft.world.item.BlockItem.setBlockEntityData(nativePick,nativeSign.getType(),output);nativePick.applyComponents(nativeSign.collectComponents());var pickup=org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(nativePick);player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);p.getInventory().clear();var pick=new io.papermc.paper.event.player.PlayerPickBlockEvent(p,target,pickup,true,0,-1);Bukkit.getPluginManager().callEvent(pick);var picked=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(p.getInventory().getItemInMainHand());check(pick.isCancelled()&&picked.has(net.minecraft.core.component.DataComponents.BLOCK_ENTITY_DATA)&&p.getInventory().getItemInMainHand().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().equals("farmstead_feast:black_canvas_sign"),"Control-pick preserves native sign text/wax data on canonical canvas item");
        var copied=p.getInventory().getItemInMainHand().clone();player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);denyBreaking=true;try{player.gameMode.destroyBlock(at);}finally{denyBreaking=false;}check(target.getState() instanceof org.bukkit.block.Sign&&((org.bukkit.block.Sign)target.getState()).isWaxed(),"Protected canvas sign break preserves native state");player.gameMode.destroyBlock(at);tick.invoke(signs);clearDrops(target.getLocation());player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);var permission=p.addAttachment(this,"minecraft.nbt.place",true);placeTatami(player,base,BlockFace.UP,copied);p.removeAttachment(permission);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);var restored=(org.bukkit.block.Sign)target.getState();check(restored.isWaxed()&&restored.getSide(org.bukkit.block.sign.Side.FRONT).getColor()==DyeColor.RED&&restored.getSide(org.bukkit.block.sign.Side.FRONT).getLine(0).equals("Bright canvas"),"Control-picked canvas sign preserves written text, dye and wax when replaced: wax="+restored.isWaxed()+" color="+restored.getSide(org.bukkit.block.sign.Side.FRONT).getColor()+" text="+restored.getSide(org.bukkit.block.sign.Side.FRONT).getLine(0));var saved=ItemStack.deserializeBytes(restored.getPersistentDataContainer().get(new NamespacedKey(plugin,"canvas_sign_item"),org.bukkit.persistence.PersistentDataType.BYTE_ARRAY));check(!org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(saved).has(net.minecraft.core.component.DataComponents.BLOCK_ENTITY_DATA),"Control-pick does not recursively store prior sign entity payloads");player.gameMode.destroyBlock(at);tick.invoke(signs);clearDrops(target.getLocation());player.setXRot(0);
    }
    void basketChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var baskets=field(plugin,"baskets");var blocks=field(plugin,"crates");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var tick=baskets.getClass().getDeclaredMethod("tick");tick.setAccessible(true);var render=baskets.getClass().getDeclaredMethod("render",org.bukkit.entity.ItemDisplay.class);render.setAccessible(true);var display=blocks.getClass().getDeclaredMethod("display",org.bukkit.block.Block.class);display.setAccessible(true);var world=player.getBukkitEntity().getWorld();var floor=world.getBlockAt(8,96,8);var block=floor.getRelative(BlockFace.UP);var p=player.getBukkitEntity();var cooldown=new NamespacedKey(plugin,"basket_cooldown");
        player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        for(String name:List.of("wooden_basket","bamboo_basket"))for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
            floor.setType(Material.STONE,false);block.setType(Material.AIR,false);clearDrops(block.getLocation());var item=(ItemStack)get.invoke(plugin,"farmstead_feast:"+name);item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Foraging Satchel"));
            player.setXRot(face==BlockFace.UP?90:face==BlockFace.DOWN?-90:0);player.setYRot(switch(face){case NORTH->0;case SOUTH->180;case EAST->90;case WEST->-90;default->0;});placeTatami(player,floor,BlockFace.UP,item);
            check(block.getType()==Material.CHEST&&p.getInventory().getItemInMainHand().getAmount()==1,"Basket placement consumes one and creates real storage "+name+" "+face);var shown=(org.bukkit.entity.ItemDisplay)display.invoke(blocks,block);
            check(shown.getPersistentDataContainer().get(new NamespacedKey(plugin,"basket_face"),org.bukkit.persistence.PersistentDataType.STRING).equals("UP"),"Basket always places upright from every player angle "+face);
            var chest=(org.bukkit.block.Chest)block.getState();check(chest.getBlockInventory().getSize()==27,"Basket has 27 persistent native slots");
            var inside=world.dropItem(block.getLocation().add(.5,1.25,.5),new ItemStack(Material.DIAMOND,3));inside.setGravity(false);inside.setVelocity(new org.bukkit.util.Vector());var outside=world.dropItem(block.getLocation().add(.5,-1,.5),new ItemStack(Material.EMERALD,2));outside.setGravity(false);outside.setVelocity(new org.bukkit.util.Vector());
            tick.invoke(baskets);check(!inside.isValid()&&outside.isValid()&&chest.getBlockInventory().containsAtLeast(new ItemStack(Material.DIAMOND),3),"Basket captures from above regardless of placement angle "+face);outside.remove();
            var waiting=world.dropItem(block.getLocation().add(.5,.5,.5),new ItemStack(Material.IRON_INGOT));waiting.setGravity(false);waiting.setVelocity(new org.bukkit.util.Vector());for(int i=0;i<7;i++)tick.invoke(baskets);check(waiting.isValid(),"Basket observes eight-tick transfer cooldown");tick.invoke(baskets);check(!waiting.isValid()&&chest.getBlockInventory().contains(Material.IRON_INGOT),"Basket resumes at the eighth loaded tick");
            chest.getBlockInventory().clear();for(int slot=0;slot<27;slot++)chest.getBlockInventory().setItem(slot,new ItemStack(Material.DIAMOND,64));chest.getBlockInventory().setItem(0,new ItemStack(Material.DIAMOND,63));shown.getPersistentDataContainer().set(cooldown,org.bukkit.persistence.PersistentDataType.INTEGER,0);
            var partial=world.dropItem(block.getLocation().add(.5,.5,.5),new ItemStack(Material.DIAMOND,3));partial.setGravity(false);tick.invoke(baskets);check(partial.isValid()&&partial.getItemStack().getAmount()==2&&chest.getBlockInventory().getItem(0).getAmount()==64,"Partial basket insertion conserves the exact remainder");partial.remove();chest.getBlockInventory().clear();
            var protectedItem=world.dropItem(block.getLocation().add(.5,.5,.5),new ItemStack(Material.GOLD_INGOT));protectedItem.setGravity(false);denyBasketPickup=true;try{tick.invoke(baskets);}finally{denyBasketPickup=false;}check(protectedItem.isValid()&&chest.getBlockInventory().isEmpty(),"Inventory pickup protection preserves world item");protectedItem.remove();
            chest.getBlockInventory().setItem(0,new ItemStack(Material.DIAMOND_AXE));player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ()));check(block.isEmpty()&&drops(block.getLocation()).stream().filter(e->e.getItemStack().isSimilar(item)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Basket breaks into one named canonical item");check(drops(block.getLocation()).stream().filter(e->e.getItemStack().getType()==Material.DIAMOND_AXE).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Basket scatters stored contents exactly once");clearDrops(block.getLocation());
        }
        player.setXRot(90);player.setYRot(0);var item=(ItemStack)get.invoke(plugin,"farmstead_feast:wooden_basket");block.setType(Material.WATER,false);placeTatami(player,floor,BlockFace.UP,item);check(((org.bukkit.block.data.Waterlogged)block.getBlockData()).isWaterlogged(),"Basket retains real native waterlogging");player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ()));check(block.getType()==Material.WATER,"Breaking waterlogged basket restores its water source");clearDrops(block.getLocation());block.setType(Material.AIR,false);
        placeTatami(player,floor,BlockFace.UP,item);var shown=(org.bukkit.entity.ItemDisplay)display.invoke(blocks,block);var chest=(org.bukkit.block.Chest)block.getState();var adjacent=block.getRelative(BlockFace.EAST);adjacent.setType(Material.CHEST,false);var data=(org.bukkit.block.data.type.Chest)adjacent.getBlockData();data.setFacing(BlockFace.NORTH);data.setType(org.bukkit.block.data.type.Chest.Type.RIGHT);adjacent.setBlockData(data,false);var separate=baskets.getClass().getDeclaredMethod("separate",org.bukkit.block.Block.class);separate.setAccessible(true);separate.invoke(baskets,adjacent);check(((org.bukkit.block.data.type.Chest)adjacent.getBlockData()).getType()==org.bukkit.block.data.type.Chest.Type.SINGLE&&chest.getBlockInventory().getSize()==27,"Adjacent native chest cannot join basket inventory");adjacent.setType(Material.AIR,false);
        var insert=baskets.getClass().getDeclaredMethod("insert",org.bukkit.inventory.Inventory.class,org.bukkit.inventory.ItemStack.class);insert.setAccessible(true);chest.getBlockInventory().clear();chest.getBlockInventory().setItem(1,new ItemStack(Material.DIAMOND,60));var remainder=(ItemStack)insert.invoke(baskets,chest.getBlockInventory(),new ItemStack(Material.DIAMOND,4));check(remainder.isEmpty()&&chest.getBlockInventory().getItem(0).getAmount()==4&&chest.getBlockInventory().getItem(1).getAmount()==60,"Basket insertion retains source first-slot order");chest.getBlockInventory().clear();
        shown.getPersistentDataContainer().set(cooldown,org.bukkit.persistence.PersistentDataType.INTEGER,0);adjacent.setType(Material.REDSTONE_BLOCK,false);var locked=world.dropItem(block.getLocation().add(.5,.5,.5),new ItemStack(Material.DIAMOND));locked.setGravity(false);tick.invoke(baskets);check(locked.isValid()&&chest.getBlockInventory().isEmpty(),"Neighbor redstone locks basket collection");adjacent.setType(Material.AIR,false);tick.invoke(baskets);check(!locked.isValid()&&chest.getBlockInventory().contains(Material.DIAMOND),"Unpowered basket resumes collection");
        var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var at=new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ());check(level.getBlockState(at).hasAnalogOutputSignal()&&net.minecraft.world.inventory.AbstractContainerMenu.getRedstoneSignalFromBlockEntity(level.getBlockEntity(at))>0,"Native comparator reads real basket fullness");
        floor.setType(Material.HOPPER,false);var lower=(net.minecraft.world.level.block.entity.HopperBlockEntity)level.getBlockEntity(new net.minecraft.core.BlockPos(8,96,8));check(net.minecraft.world.level.block.entity.HopperBlockEntity.suckInItems(level,lower)&&((org.bukkit.block.Hopper)floor.getState()).getInventory().contains(Material.DIAMOND)&&chest.getBlockInventory().isEmpty(),"Native hopper extracts one basket item without duplication");((org.bukkit.block.Hopper)floor.getState()).getInventory().clear();floor.setType(Material.STONE,false);
        var above=world.getBlockAt(8,98,8);above.setType(Material.HOPPER,false);((org.bukkit.block.Hopper)above.getState()).getInventory().setItem(0,new ItemStack(Material.DIAMOND));var topAt=new net.minecraft.core.BlockPos(8,98,8);var top=(net.minecraft.world.level.block.entity.HopperBlockEntity)level.getBlockEntity(topAt);top.setCooldown(0);net.minecraft.world.level.block.entity.HopperBlockEntity.pushItemsTick(level,topAt,level.getBlockState(topAt),top);check(chest.getBlockInventory().contains(Material.DIAMOND)&&((org.bukkit.block.Hopper)above.getState()).getInventory().isEmpty()&&shown.getPersistentDataContainer().getOrDefault(cooldown,org.bukkit.persistence.PersistentDataType.INTEGER,0)==8,"Native hopper insertion into empty basket sets source cooldown");chest.getBlockInventory().clear();above.setType(Material.AIR,false);
        world.getBlockAt(8,98,8).setType(Material.STONE,false);p.getInventory().setItemInMainHand(new ItemStack(Material.AIR));var interact=new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,null,block,BlockFace.UP,org.bukkit.inventory.EquipmentSlot.HAND);Bukkit.getPluginManager().callEvent(interact);check(p.getOpenInventory().getTopInventory().getSize()==27,"Basket opens even with a solid block above");p.closeInventory();world.getBlockAt(8,98,8).setType(Material.AIR,false);
        denyBreaking=true;try{player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ()));}finally{denyBreaking=false;}check(display.invoke(blocks,block)==shown&&block.getType()==Material.CHEST,"Protected basket breaking retains storage and owned identity");player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ()));clearDrops(block.getLocation());player.setXRot(0);
    }
    void matChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var mats=field(plugin,"mats");var blocks=field(plugin,"crates");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var display=blocks.getClass().getDeclaredMethod("display",org.bukkit.block.Block.class);display.setAccessible(true);var world=player.getBukkitEntity().getWorld();var base=world.getBlockAt(12,92,12);var root=base.getRelative(BlockFace.UP);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        for(String name:List.of("canvas_rug","half_tatami_mat","full_tatami_mat"))for(var facing:List.of(BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
            player.setYRot(switch(facing){case NORTH->180;case SOUTH->0;case EAST->-90;default->90;});var head=root.getRelative(facing);
            base.setType(Material.STONE,false);head.getRelative(BlockFace.DOWN).setType(Material.STONE,false);root.setType(Material.AIR,false);head.setType(Material.AIR,false);clearDrops(root.getLocation());
            var item=(ItemStack)get.invoke(plugin,"farmstead_feast:"+name);item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Woven Keepsake"));placeTatami(player,base,BlockFace.UP,item);
            check(root.getType()==Material.WHITE_CARPET&&player.getBukkitEntity().getInventory().getItemInMainHand().getAmount()==1,"Native mat placement consumes one canonical item "+name+" "+facing);
            var shown=(org.bukkit.entity.ItemDisplay)display.invoke(blocks,root);check(shown!=null&&shown.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().startsWith("farmstead_feast:"),"Mat renders original source model "+name);
            check(shown.getPersistentDataContainer().get(new NamespacedKey(plugin,"mat_face"),org.bukkit.persistence.PersistentDataType.STRING).equals((name.equals("full_tatami_mat")?facing:facing.getOppositeFace()).name()),"Source mat facing "+name+" "+facing);
            if(name.equals("full_tatami_mat")){check(head.getType()==Material.WHITE_CARPET&&display.invoke(blocks,head)!=null,"Full mat owns both blocks");var events=new org.bukkit.event.world.EntitiesLoadEvent(root.getChunk(),List.of(shown,(org.bukkit.entity.Entity)display.invoke(blocks,head)));Bukkit.getPluginManager().callEvent(events);}
            var broken=name.equals("full_tatami_mat")&&facing==BlockFace.SOUTH?head:root;player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(broken.getX(),broken.getY(),broken.getZ()));
            check(root.isEmpty()&&(!name.equals("full_tatami_mat")||head.isEmpty()),"Breaking either full-mat half removes its pair "+name+" "+facing);
            check(drops(root.getLocation()).stream().filter(e->e.getItemStack().isSimilar(item)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Mat drops one named canonical item, never two "+name+" "+facing);clearDrops(root.getLocation());
        }
        player.setYRot(0);var head=root.getRelative(BlockFace.SOUTH);var item=(ItemStack)get.invoke(plugin,"farmstead_feast:full_tatami_mat");base.setType(Material.STONE,false);head.getRelative(BlockFace.DOWN).setType(Material.STONE,false);head.setType(Material.STONE,false);placeTatami(player,base,BlockFace.UP,item);check(root.isEmpty()&&head.getType()==Material.STONE&&player.getBukkitEntity().getInventory().getItemInMainHand().getAmount()==2,"Blocked second mat half leaves blocks and inventory intact");head.setType(Material.AIR,false);
        denyMatHead=true;try{placeTatami(player,base,BlockFace.UP,item);}finally{denyMatHead=false;}check(root.isEmpty()&&head.isEmpty()&&player.getBukkitEntity().getInventory().getItemInMainHand().getAmount()==2,"Protected second mat half rolls back both placement positions without consumption");
        placeTatami(player,base,BlockFace.UP,item);head.getRelative(BlockFace.DOWN).setType(Material.AIR,false);Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockPhysicsEvent(head,Material.AIR.createBlockData()));check(root.isEmpty()&&head.isEmpty()&&drops(root.getLocation()).stream().filter(e->e.getItemStack().isSimilar(item)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Loss of either support drops a single full mat");clearDrops(root.getLocation());
        var rug=(ItemStack)get.invoke(plugin,"farmstead_feast:canvas_rug");placeTatami(player,base,BlockFace.UP,rug);base.setType(Material.AIR,false);var physics=new org.bukkit.event.block.BlockPhysicsEvent(root,Material.AIR.createBlockData());Bukkit.getPluginManager().callEvent(physics);check(physics.isCancelled()&&root.getType()==Material.WHITE_CARPET,"Canvas Rug retains source floating support behavior");player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(root.getX(),root.getY(),root.getZ()));clearDrops(root.getLocation());base.setType(Material.STONE,false);
        var half=(ItemStack)get.invoke(plugin,"farmstead_feast:half_tatami_mat");placeTatami(player,base,BlockFace.UP,half);denyBreaking=true;try{player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(root.getX(),root.getY(),root.getZ()));}finally{denyBreaking=false;}check(root.getType()==Material.WHITE_CARPET&&display.invoke(blocks,root)!=null,"Protected mat break preserves its identity");player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(root.getX(),root.getY(),root.getZ()));check(root.isEmpty()&&drops(root.getLocation()).isEmpty(),"Creative mat breaking does not create an item");player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
    }
    void villageChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var villages=field(plugin,"villages");var spec=(JsonObject)field(villages,"spec");var registry=player.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.PROCESSOR_LIST);
        var install=villages.getClass().getDeclaredMethod("install");install.setAccessible(true);install.invoke(villages);install.invoke(villages);
        for(var entry:spec.getAsJsonObject("targets").entrySet()){
            var list=registry.getValue(net.minecraft.resources.Identifier.parse(entry.getKey())).list();var processors=list.stream().filter(p->p.getClass().getName().endsWith("VillageGeneration$Crops")).toList();check(processors.size()==1,"Village processor installation is idempotent "+entry.getKey());
            var processor=processors.getFirst();var rules=spec.getAsJsonObject("rules").getAsJsonArray(entry.getValue().getAsString());var settings=new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings();
            for(var type:List.of(Material.WHEAT,Material.POTATOES,Material.CARROTS))for(int i=0;i<100;i++){
                var at=new net.minecraft.core.BlockPos(100+i,85,30);var state=((org.bukkit.craftbukkit.block.data.CraftBlockData)type.createBlockData()).getState();var input=new net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo(at,state,null);
                var random=net.minecraft.util.RandomSource.create(net.minecraft.util.Mth.getSeed(at));String expected=null;
                for(var rule:rules){var row=rule.getAsJsonObject();if(type.name().toLowerCase(java.util.Locale.ROOT).equals(row.get("input").getAsString())&&random.nextFloat()<row.get("chance").getAsFloat()){expected=switch(row.get("output").getAsString()){case "cabbage_crop"->"cabbages";case "onion_crop"->"onions";default->"tomatoes";};break;}}
                var actual=processor.processBlock(player.level(),at,at,at,input,settings);
                check(expected==null?actual==input:actual.state().isAir()&&actual.nbt().getStringOr("farmstead_crop","").equals(expected),"Village rules preserve source ordered conditional draws "+entry.getKey()+" "+type+" "+i);
            }
        }
        var level=(net.minecraft.server.level.ServerLevel)player.level();var world=player.getBukkitEntity().getWorld();var initialize=villages.getClass().getDeclaredMethod("initialize",org.bukkit.entity.Entity.class);initialize.setAccessible(true);
        var pools=player.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.TEMPLATE_POOL);
        for(var row:spec.getAsJsonArray("pools")){var value=row.getAsJsonObject();var pool=pools.getValue(net.minecraft.resources.Identifier.parse(value.get("pool").getAsString()));var added=pool.getTemplates().stream().filter(pair->pair.getFirst().toString().contains("farmstead_feast:village/houses/")).toList();check(added.size()==1&&added.getFirst().getSecond()==value.get("weight").getAsInt(),"Village jigsaw pool retains exact source weight "+value.get("pool"));}
        for(var target:spec.getAsJsonObject("targets").entrySet()){
            var at=new net.minecraft.core.BlockPos(60,90,60);var processor=registry.getValue(net.minecraft.resources.Identifier.parse(target.getKey())).list().getLast();var settings=new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setBoundingBox(new net.minecraft.world.level.levelgen.structure.BoundingBox(50,89,50,70,93,70));
            var input=new net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo(at,net.minecraft.world.level.block.Blocks.WHEAT.defaultBlockState(),null);var tag=new net.minecraft.nbt.CompoundTag();tag.putString("farmstead_crop","cabbages");var output=new net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo(at,net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),tag);
            world.getBlockAt(60,89,60).setType(Material.FARMLAND,false);world.getBlockAt(60,90,60).setType(Material.AIR,false);world.getBlockAt(60,91,60).setType(Material.AIR,false);
            processor.finalizeProcessing(level,at,at,List.of(input),List.of(output),settings);
            var marker=world.getNearbyEntities(new Location(world,60.5,90,60.5),.1,.1,.1).stream().filter(e->e instanceof org.bukkit.entity.Marker).findFirst().orElseThrow();initialize.invoke(villages,marker);
            check(world.getNearbyEntities(new Location(world,60.5,90,60.5),.1,.1,.1).stream().anyMatch(e->e.getScoreboardTags().contains("farmstead_feast.cabbage_crop")),"Native village rule finalization creates canonical crop "+target.getKey());
            for(var entity:new ArrayList<>(world.getNearbyEntities(new Location(world,60.5,90,60.5),2,2,2)))if(!(entity instanceof org.bukkit.entity.Player))entity.remove();
        }
        for(String name:List.of("plains","snowy","savanna","desert","taiga")){
            var id=net.minecraft.resources.Identifier.parse("farmstead_feast:village/houses/"+name+"_compost_pile");var template=level.getStructureTemplateManager().get(id).orElseThrow();check(template.getSize().getX()>0,"Original village template loads through native data fixer "+name);
            for(var rotation:net.minecraft.world.level.block.Rotation.values()){
                var origin=new net.minecraft.core.BlockPos(48,100,48);var settings=new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setRotation(rotation).setIgnoreEntities(false);
                for(var entity:new ArrayList<>(world.getNearbyEntities(new Location(world,48,103,48),22,12,22)))if(!(entity instanceof org.bukkit.entity.Player))entity.remove();
                for(int x=30;x<70;x++)for(int y=99;y<115;y++)for(int z=30;z<70;z++)world.getBlockAt(x,y,z).setType(Material.AIR,false);
                check(template.placeInWorld(level,origin,origin,settings,net.minecraft.util.RandomSource.create(44),2),"Native village template placement "+name+" "+rotation);
                var markers=new ArrayList<org.bukkit.entity.Entity>();for(var entity:world.getNearbyEntities(new Location(world,48,103,48),22,12,22))if(entity instanceof org.bukkit.entity.Marker&&entity.getScoreboardTags().stream().anyMatch(t->t.startsWith("farmstead_feast.village.")))markers.add(entity);
                check(!markers.isEmpty(),"Original custom village blocks survive template entity rotation "+name+" "+rotation);
                for(var marker:markers){var tags=Set.copyOf(marker.getScoreboardTags());var block=marker.getLocation().getBlock();initialize.invoke(villages,marker);check(!marker.isValid(),"Village generation marker is consumed exactly once");
                    if(tags.contains("farmstead_feast.village.organic_compost")){var display=world.getNearbyEntities(block.getLocation().add(.5,.5,.5),.1,.1,.1).stream().filter(e->e instanceof org.bukkit.entity.ItemDisplay).findFirst().orElseThrow();int expected=tags.stream().filter(t->t.startsWith("farmstead_feast.village.composting=")).mapToInt(t->Integer.parseInt(t.substring(t.indexOf('=')+1))).findFirst().orElseThrow();check(display.getPersistentDataContainer().getOrDefault(new NamespacedKey(plugin,"compost_stage"),org.bukkit.persistence.PersistentDataType.INTEGER,-1)==expected,"Generated compost retains original source stage");}
                    if(tags.stream().anyMatch(t->Set.of("farmstead_feast.village.cabbages","farmstead_feast.village.onions","farmstead_feast.village.tomatoes").contains(t)))check(world.getNearbyEntities(block.getLocation().add(.5,0,.5),.1,.1,.1).stream().anyMatch(e->e instanceof org.bukkit.entity.ItemDisplay&&e.getScoreboardTags().contains("cnk.crop")),"Generated village crop initializes canonical progression");
                }
            }
        }
    }
    void wildGenerationChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var generation=field(plugin,"wildGeneration");var configured=(JsonObject)field(generation,"configured");var modifiers=(JsonObject)field(generation,"modifiers");
        var allows=generation.getClass().getDeclaredMethod("allows",JsonObject.class,net.minecraft.core.Holder.class);allows.setAccessible(true);var patch=generation.getClass().getDeclaredMethod("patch",org.bukkit.generator.LimitedRegion.class,JsonObject.class,net.minecraft.core.BlockPos.class,Random.class);patch.setAccessible(true);
        var registry=player.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.BIOME);
        var beach=registry.get(net.minecraft.resources.Identifier.parse("minecraft:beach")).orElseThrow();var forest=registry.get(net.minecraft.resources.Identifier.parse("minecraft:forest")).orElseThrow();var swamp=registry.get(net.minecraft.resources.Identifier.parse("minecraft:swamp")).orElseThrow();var desert=registry.get(net.minecraft.resources.Identifier.parse("minecraft:desert")).orElseThrow();var cave=registry.get(net.minecraft.resources.Identifier.parse("minecraft:lush_caves")).orElseThrow();var taiga=registry.get(net.minecraft.resources.Identifier.parse("minecraft:taiga")).orElseThrow();var mushrooms=registry.get(net.minecraft.resources.Identifier.parse("minecraft:mushroom_fields")).orElseThrow();
        check((boolean)allows.invoke(generation,modifiers.getAsJsonObject("wild_cabbages"),beach)&&!(boolean)allows.invoke(generation,modifiers.getAsJsonObject("wild_cabbages"),forest),"Wild Cabbage preserves source beach biome restriction");
        check((boolean)allows.invoke(generation,modifiers.getAsJsonObject("wild_carrots"),forest)&&!(boolean)allows.invoke(generation,modifiers.getAsJsonObject("wild_carrots"),taiga)&&!(boolean)allows.invoke(generation,modifiers.getAsJsonObject("wild_carrots"),cave),"Wild Carrot preserves source temperature and cave exclusions");
        check((boolean)allows.invoke(generation,modifiers.getAsJsonObject("wild_rice"),swamp)&&!(boolean)allows.invoke(generation,modifiers.getAsJsonObject("wild_rice"),desert)&&!(boolean)allows.invoke(generation,modifiers.getAsJsonObject("wild_rice"),cave),"Wild Rice preserves pinned common wet/underground biome tags");
        check((boolean)allows.invoke(generation,modifiers.getAsJsonObject("brown_mushroom_colony"),mushrooms)&&!(boolean)allows.invoke(generation,modifiers.getAsJsonObject("brown_mushroom_colony"),forest),"Colonies preserve source mushroom-biome restriction");
        var world=player.getBukkitEntity().getWorld();var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var origin=new net.minecraft.core.BlockPos(8,110,8);var key=new NamespacedKey(plugin,"crate_kind");var ageKey=new NamespacedKey(plugin,"colony_age");var blocks=field(plugin,"crates");var track=blocks.getClass().getDeclaredMethod("track",org.bukkit.entity.Entity.class);track.setAccessible(true);
        for(String feature:List.of("patch_wild_cabbages","patch_wild_beetroots","patch_wild_carrots","patch_wild_onions","patch_wild_potatoes","patch_wild_tomatoes","patch_brown_mushroom_colony","patch_red_mushroom_colony","patch_sandy_shrub")){
            Material ground=feature.contains("mushroom")?Material.MYCELIUM:feature.contains("cabbages")||feature.contains("beetroots")||feature.contains("shrub")?Material.SAND:Material.DIRT;
            for(int x=1;x<=15;x++)for(int z=1;z<=15;z++){world.getBlockAt(x,109,z).setType(ground,false);for(int y=110;y<=114;y++)world.getBlockAt(x,y,z).setType(Material.AIR,false);}
            var region=new org.bukkit.craftbukkit.generator.CraftLimitedRegion(level,new net.minecraft.world.level.ChunkPos(0,0));int count=(int)patch.invoke(generation,region,configured.getAsJsonObject(feature),origin,new Random(19));
            var generated=(List<net.minecraft.world.entity.Entity>)field(region,"entities");check(count>0&&!generated.isEmpty(),"Original configured patch places actual owned plants "+feature);
            List<org.bukkit.entity.Entity> roots=new ArrayList<>();
            for(var nativeEntity:generated){level.addFreshEntity(nativeEntity);var display=(org.bukkit.entity.ItemDisplay)nativeEntity.getBukkitEntity();roots.add(display);track.invoke(blocks,display);String name=display.getPersistentDataContainer().get(key,org.bukkit.persistence.PersistentDataType.STRING);var at=display.getLocation();check(Math.abs(at.getX()-8.5)<=6&&Math.abs(at.getZ()-8.5)<=6&&at.getBlockY()==110,"Patch retains source horizontal/vertical bounds on flat ground "+feature);check(name!=null&&display.getItemStack().hasData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL),"Generated plant retains identity/model "+feature);
                if(name.endsWith("_mushroom_colony")){int age=display.getPersistentDataContainer().getOrDefault(ageKey,org.bukkit.persistence.PersistentDataType.INTEGER,-1);check(age>=0&&age<=3,"Generated colony retains source randomized age "+feature);}
                if(!name.endsWith("_mushroom_colony")&&!name.equals("sandy_shrub"))check(Math.abs(at.getX()-8.5)<=4&&Math.abs(at.getZ()-8.5)<=4,"Wild primary plants use source shorter spread "+feature);
            }
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesLoadEvent(world.getChunkAt(0,0),roots));
            for(var entity:roots){var at=entity.getLocation().getBlock();check(entity.getScoreboardTags().contains("farmstead_feast.hidden_plant"),"Loaded generated plants receive owned backing masking "+feature);entity.remove();at.setType(Material.AIR,false);}
        }
        var endBiome=registry.get(net.minecraft.resources.Identifier.parse("minecraft:end_highlands")).orElseThrow();check((boolean)allows.invoke(generation,modifiers.getAsJsonObject("ends_delight:chorus_succulent"),endBiome)&&!(boolean)allows.invoke(generation,modifiers.getAsJsonObject("ends_delight:chorus_succulent"),forest),"Succulent generation is restricted to source End Highlands");
        for(int x=1;x<=15;x++)for(int z=1;z<=15;z++){world.getBlockAt(x,109,z).setType(Material.END_STONE,false);for(int y=110;y<=114;y++)world.getBlockAt(x,y,z).setType(Material.AIR,false);}
        net.minecraft.world.level.levelgen.Heightmap.primeHeightmaps(level.getChunkAt(origin),java.util.EnumSet.of(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE));
        var endRegion=new org.bukkit.craftbukkit.generator.CraftLimitedRegion(level,new net.minecraft.world.level.ChunkPos(0,0));int endCount=(int)patch.invoke(generation,endRegion,configured.getAsJsonObject("chorus_succulent"),origin,new Random(46));check(endCount>0&&endCount<=20,"Source succulent patch performs twenty surface attempts");
        for(var entity:(List<net.minecraft.world.entity.Entity>)field(endRegion,"entities")){var at=entity.blockPosition();check(Math.abs(at.getX()-8)<=7&&Math.abs(at.getZ()-8)<=7&&level.getBlockState(at.below()).is(net.minecraft.world.level.block.Blocks.END_STONE),"Generated succulent keeps source horizontal bounds and supported surface");var display=(org.bukkit.entity.ItemDisplay)entity.getBukkitEntity();int age=display.getPersistentDataContainer().getOrDefault(ageKey,org.bukkit.persistence.PersistentDataType.INTEGER,-1);check(age>=0&&age<=2,"Generated succulent has one to three source clusters");}
        var crimson=registry.get(net.minecraft.resources.Identifier.parse("minecraft:crimson_forest")).orElseThrow();check((boolean)allows.invoke(generation,modifiers.getAsJsonObject("nethersdelight:propelplant_patch"),crimson)&&!(boolean)allows.invoke(generation,modifiers.getAsJsonObject("nethersdelight:propelplant_patch"),forest),"Propelplants use source Crimson Forest biome membership");
        for(int x=1;x<=15;x++)for(int z=1;z<=15;z++){world.getBlockAt(x,109,z).setType(Material.CRIMSON_NYLIUM,false);for(int y=110;y<=114;y++)world.getBlockAt(x,y,z).setType(Material.AIR,false);}
        var netherRegion=new org.bukkit.craftbukkit.generator.CraftLimitedRegion(level,new net.minecraft.world.level.ChunkPos(0,0));int netherCount=(int)patch.invoke(generation,netherRegion,configured.getAsJsonObject("propelplant_patch"),origin,new Random(47));check(netherCount>0,"Source Propelplant patch generates on nylium");
        var wild=field(plugin,"wildPlants");var pearl=wild.getClass().getDeclaredMethod("pearl",org.bukkit.block.Block.class,boolean.class);pearl.setAccessible(true);var tick=wild.getClass().getDeclaredMethod("randomTick",org.bukkit.block.Block.class,net.minecraft.util.RandomSource.class);tick.setAccessible(true);
        var forget=blocks.getClass().getDeclaredMethod("forget",org.bukkit.block.Block.class);forget.setAccessible(true);
        var generatedPropel=(List<net.minecraft.world.entity.Entity>)field(netherRegion,"entities");List<org.bukkit.block.Block> propelBlocks=new ArrayList<>();
        for(var entity:generatedPropel){var at=entity.blockPosition();check(Math.abs(at.getX()-8)<=3&&Math.abs(at.getZ()-8)<=3&&at.getY()>=110&&at.getY()<=112,"Propelplants retain source patch bounds and column heights");level.addFreshEntity(entity);track.invoke(blocks,entity.getBukkitEntity());propelBlocks.add(world.getBlockAt(at.getX(),at.getY(),at.getZ()));}
        var top=propelBlocks.stream().filter(b->!propelBlocks.contains(b.getRelative(BlockFace.UP))).findFirst().orElseThrow();pearl.invoke(wild,top,true);var p=player.getBukkitEntity();p.getInventory().setItemInMainHand(new ItemStack(Material.AIR));
        long before=world.getEntitiesByClass(org.bukkit.entity.Item.class).stream().filter(e->e.getLocation().distanceSquared(top.getLocation())<16).count();var use=new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),top,BlockFace.UP,EquipmentSlot.HAND);Bukkit.getPluginManager().callEvent(use);check(use.isCancelled(),"Ripe Propelplant handles pearl harvest");
        check(world.getEntitiesByClass(org.bukkit.entity.Item.class).stream().filter(e->e.getLocation().distanceSquared(top.getLocation())<16).count()>before,"Harvest yields source Propelpearls");
        var isPearl=wild.getClass().getDeclaredMethod("pearl",org.bukkit.block.Block.class);isPearl.setAccessible(true);check(!(boolean)isPearl.invoke(wild,top),"Harvest clears ripe state");
        for(int i=0;i<1000&&!(boolean)isPearl.invoke(wild,top);i++)tick.invoke(wild,top,level.getRandom());check((boolean)isPearl.invoke(wild,top)||propelBlocks.stream().anyMatch(b->!b.getRelative(BlockFace.UP).isEmpty()&&!propelBlocks.contains(b.getRelative(BlockFace.UP))),"Native random ticks renew pearls or grow their bud");
        for(var block:propelBlocks){forget.invoke(blocks,block);block.setType(Material.AIR,false);}for(var display:world.getEntitiesByClass(org.bukkit.entity.ItemDisplay.class))if(display.getScoreboardTags().contains("farmstead_feast.hidden_plant")&&display.getLocation().getBlockY()>=110&&display.getLocation().getBlockY()<=114){forget.invoke(blocks,display.getLocation().getBlock());display.getLocation().getBlock().setType(Material.AIR,false);}
        for(int x=1;x<=15;x++)for(int z=1;z<=15;z++){world.getBlockAt(x,109,z).setType(Material.DIRT,false);world.getBlockAt(x,110,z).setType(Material.WATER,false);world.getBlockAt(x,111,z).setType(Material.AIR,false);}
        net.minecraft.world.level.levelgen.Heightmap.primeHeightmaps(level.getChunkAt(origin),java.util.EnumSet.of(net.minecraft.world.level.levelgen.Heightmap.Types.OCEAN_FLOOR_WG));
        var region=new org.bukkit.craftbukkit.generator.CraftLimitedRegion(level,new net.minecraft.world.level.ChunkPos(0,0));int count=(int)patch.invoke(generation,region,configured.getAsJsonObject("patch_wild_rice"),origin,new Random(19));check(count>0,"Wild Rice source ocean-floor attempts find shallow source water");
        for(var entity:(List<net.minecraft.world.entity.Entity>)field(region,"entities")){var at=entity.blockPosition();check(level.getFluidState(at).isSource()&&level.getBlockState(at.above()).is(net.minecraft.world.level.block.Blocks.SMALL_DRIPLEAF),"Generated Rice retains waterlogged pair");}
    }
    void tatamiChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);var item=(ItemStack)get.invoke(plugin,"farmstead_feast:tatami");item.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Named Tatami"));
        var blocks=field(plugin,"crates");var type=blocks.getClass();var loaded=(Map<String,org.bukkit.entity.ItemDisplay>)field(blocks,"loaded");var variants=(JsonObject)field(blocks,"tatamiVariants");
        var tick=type.getDeclaredMethod("tick");tick.setAccessible(true);var facing=type.getDeclaredMethod("facing",org.bukkit.entity.ItemDisplay.class);facing.setAccessible(true);var paired=type.getDeclaredMethod("paired",org.bukkit.entity.ItemDisplay.class);paired.setAccessible(true);
        var world=Bukkit.getWorlds().getFirst();var base=world.getBlockAt(8,90,8);base.setType(Material.STONE);
        java.util.function.Function<Block,org.bukkit.entity.ItemDisplay> display=b->loaded.values().stream().filter(e->e.getLocation().getBlock().equals(b)).findFirst().orElseThrow();
        player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.setShiftKeyDown(false);
        for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
            var first=base.getRelative(face);var second=first.getRelative(face);var third=second.getRelative(face);var fourth=third.getRelative(face);for(var b:List.of(first,second,third,fourth))b.setType(Material.AIR);
            placeTatami(player,base,face,item);check(first.getType()==Material.WHITE_WOOL&&player.getBukkitEntity().getInventory().getItemInMainHand().getAmount()==1,"Native Tatami placement consumes one and keeps wool collision "+face);
            var a=display.apply(first);check(facing.invoke(blocks,a)==face.getOppositeFace()&&!(boolean)paired.invoke(blocks,a),"Initial Tatami keeps source facing and unpaired state "+face);
            placeTatami(player,first,face,item);var b=display.apply(second);check((boolean)paired.invoke(blocks,a)&&(boolean)paired.invoke(blocks,b)&&facing.invoke(blocks,a)==face&&facing.invoke(blocks,b)==face.getOppositeFace(),"Adjacent Tatami forms an opposite-facing pair "+face);
            var all=List.copyOf(loaded.values());loaded.clear();Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesLoadEvent(base.getChunk(),new ArrayList<org.bukkit.entity.Entity>(all)));tick.invoke(blocks);
            check((boolean)paired.invoke(blocks,a)&&(boolean)paired.invoke(blocks,b),"Tatami pairing survives entity reload "+face);
            for(var shown:List.of(a,b)){
                var variant=variants.getAsJsonObject("facing="+((BlockFace)facing.invoke(blocks,shown)).name().toLowerCase(java.util.Locale.ROOT)+",paired=true");
                check(shown.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().equals(variant.get("model").getAsString().replace("farmersdelight:block/","farmstead_feast:")),"Paired Tatami uses original source cube variant "+face);
                var actualRotation=new org.joml.Quaternionf().rotationX((float)Math.toRadians(shown.getPitch())).mul(shown.getTransformation().getLeftRotation());var expectedRotation=new org.joml.Quaternionf().rotationX((float)Math.toRadians(variant.has("x")?variant.get("x").getAsFloat():0));
                check(Math.abs(Math.IEEEremainder(shown.getYaw()-180-(variant.has("y")?variant.get("y").getAsFloat():0),360))<.001&&Math.abs(Math.abs(actualRotation.dot(expectedRotation))-1)<.001,"Tatami compensates item-display half-turn for source blockstate "+face);
            }
            for(var drop:drops(second.getLocation()))drop.remove();player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(second.getX(),second.getY(),second.getZ()));
            check(!(boolean)paired.invoke(blocks,a),"Breaking partner immediately unpairs Tatami "+face);
            check(drops(second.getLocation()).stream().filter(e->e.getItemStack().isSimilar(item)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Tatami drops one named canonical item "+face);
            tick.invoke(blocks);check(a.getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().equals("farmstead_feast:tatami_half"),"Unpaired Tatami restores the single-block model "+face);
            check(loaded.containsValue(a)&&a.isValid()&&first.getType()==Material.WHITE_WOOL,"Remaining Tatami retains anchor after partner break "+face+" block="+first.getType()+" valid="+a.isValid()+" loaded="+loaded.containsValue(a)+" position="+a.getLocation());
            player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);player.getBukkitEntity().getInventory().clear();var pick=new io.papermc.paper.event.player.PlayerPickBlockEvent(player.getBukkitEntity(),first,new ItemStack(Material.WHITE_WOOL),false,0,-1);Bukkit.getPluginManager().callEvent(pick);check(pick.isCancelled()&&player.getBukkitEntity().getInventory().getItemInMainHand().isSimilar(item),"Creative pick returns canonical Tatami instead of render variant "+face+" actual="+player.getBukkitEntity().getInventory().getItemInMainHand()+" cancelled="+pick.isCancelled()+" slot="+pick.getTargetSlot());player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
            player.setShiftKeyDown(true);placeTatami(player,first,face,item);b=display.apply(second);check(!(boolean)paired.invoke(blocks,a)&&!(boolean)paired.invoke(blocks,b),"Sneak placement keeps both Tatami unpaired "+face);player.setShiftKeyDown(false);
            placeTatami(player,second,face,item);var c=display.apply(third);check(!(boolean)paired.invoke(blocks,a)&&(boolean)paired.invoke(blocks,b)&&(boolean)paired.invoke(blocks,c),"An unpaired Tatami can form a new pair without claiming a third block "+face);
            placeTatami(player,third,face,item);check(!(boolean)paired.invoke(blocks,display.apply(fourth)),"Existing pair cannot acquire a third member "+face);
            player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);for(var block:List.of(fourth,third,second,first))player.gameMode.destroyBlock(new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ()));tick.invoke(blocks);player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        }
        denyPlacement=true;try{placeTatami(player,base,BlockFace.UP,item);check(base.getRelative(BlockFace.UP).isEmpty()&&player.getBukkitEntity().getInventory().getItemInMainHand().getAmount()==2,"Protected Tatami placement consumes nothing");}finally{denyPlacement=false;}
        placeTatami(player,base,BlockFace.EAST,item);var first=base.getRelative(BlockFace.EAST);placeTatami(player,first,BlockFace.EAST,item);var second=first.getRelative(BlockFace.EAST);var moved=display.apply(second);var target=second.getRelative(BlockFace.SOUTH);target.setType(Material.AIR);var piston=second.getRelative(BlockFace.NORTH);piston.setType(Material.PISTON);
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.block.BlockPistonExtendEvent(piston,List.of(second),BlockFace.SOUTH));second.setType(Material.AIR,false);target.setType(Material.WHITE_WOOL,false);tick.invoke(blocks);
        check(moved.getLocation().getBlock().equals(target)&&facing.invoke(blocks,moved)==BlockFace.WEST&&!(boolean)paired.invoke(blocks,moved)&&!(boolean)paired.invoke(blocks,display.apply(first)),"Piston movement preserves Tatami facing and unpairs separated blocks");
        first.setType(Material.AIR);target.setType(Material.AIR);piston.setType(Material.AIR);tick.invoke(blocks);base.setType(Material.AIR);player.getBukkitEntity().getInventory().clear();
        var furnace=world.getBlockAt(12,83,12);furnace.setType(Material.FURNACE);var inventory=((org.bukkit.block.Furnace)furnace.getState()).getInventory();inventory.setSmelting(new ItemStack(Material.SAND));inventory.setFuel(item);
        var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var pos=new net.minecraft.core.BlockPos(12,83,12);net.minecraft.world.level.block.entity.AbstractFurnaceBlockEntity.serverTick(level,pos,level.getBlockState(pos),(net.minecraft.world.level.block.entity.AbstractFurnaceBlockEntity)level.getBlockEntity(pos));check(((org.bukkit.block.Furnace)furnace.getState()).getBurnTime()==400,"Tatami burns for the source 400 ticks");inventory.clear();furnace.setType(Material.AIR);
    }
    void tradeChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=(JavaPlugin)Bukkit.getPluginManager().getPlugin("FarmsteadFeast");JsonObject manifest;
        try(var reader=new InputStreamReader(plugin.getResource("recipes.json"),StandardCharsets.UTF_8)){manifest=JsonParser.parseReader(reader).getAsJsonObject();}catch(IOException error){throw new IllegalStateException(error);}
        var world=Bukkit.getWorlds().getFirst();var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var p=player.getBukkitEntity();p.closeInventory();p.getInventory().clear();player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.setPos(8.5,85,8.5);
        var farmer=world.spawn(new org.bukkit.Location(world,9.5,85,8.5),org.bukkit.entity.Villager.class);farmer.setProfession(org.bukkit.entity.Villager.Profession.FARMER);var handle=((org.bukkit.craftbukkit.entity.CraftVillager)farmer).getHandle();
        var params=new net.minecraft.world.level.storage.loot.LootParams.Builder(level).withParameter(net.minecraft.world.level.storage.loot.parameters.LootContextParams.ORIGIN,handle.position()).withParameter(net.minecraft.world.level.storage.loot.parameters.LootContextParams.THIS_ENTITY,handle).withParameter(net.minecraft.world.level.storage.loot.parameters.LootContextParams.ADDITIONAL_COST_COMPONENT_ALLOWED,net.minecraft.util.Unit.INSTANCE).create(net.minecraft.world.level.storage.loot.parameters.LootContextParamSets.VILLAGER_TRADE);
        var context=new net.minecraft.world.level.storage.loot.LootContext.Builder(params).create(Optional.empty());
        var registry=level.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.VILLAGER_TRADE);
        net.minecraft.world.item.trading.MerchantOffer sampleWanderer=null;
        for(var value:manifest.getAsJsonArray("trades")){
            var row=value.getAsJsonObject();String id=row.get("item").getAsString();var crop=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(stack(manifest.getAsJsonObject("items").getAsJsonObject(id).getAsJsonObject("stack")));
            var key=net.minecraft.resources.ResourceKey.<net.minecraft.world.item.trading.VillagerTrade>create(net.minecraft.core.registries.Registries.VILLAGER_TRADE,net.minecraft.resources.Identifier.parse(row.get("trade").getAsString()));
            var offer=registry.getOptional(key).orElseThrow().getOffer(context);check(offer!=null,"Native trade registry produces offer "+key);
            check(offer.getBaseCostA().getCount()==row.get("cost_count").getAsInt()&&offer.getMaxUses()==row.get("max_uses").getAsInt()&&offer.getXp()==row.get("xp").getAsInt()&&Math.abs(offer.getPriceMultiplier()-.05)<.00001,"Native trade keeps source/canonical price, stock, XP and discount "+id);
            boolean buying=row.get("kind").getAsString().equals("farmer");String pool=buying?"farmer/level_"+row.get("level").getAsInt():"wandering_trader/common";
            var tag=net.minecraft.tags.TagKey.create(net.minecraft.core.registries.Registries.VILLAGER_TRADE,net.minecraft.resources.Identifier.parse("minecraft:"+pool));
            check(registry.get(tag).orElseThrow().stream().filter(holder->holder.is(key)).count()==1,"Native pool contains exactly one canonical trade "+key);
            if(buying){
                var valid=crop.copyWithCount(offer.getCostA().getCount()+3);valid.set(net.minecraft.core.component.DataComponents.CUSTOM_NAME,net.minecraft.network.chat.Component.literal("Named crop"));
                check(offer.satisfiedBy(valid,net.minecraft.world.item.ItemStack.EMPTY),"Native farmer accepts renamed canonical crop "+id);
                var wrong=crop.copyWithCount(64);wrong.set(net.minecraft.core.component.DataComponents.ITEM_MODEL,net.minecraft.resources.Identifier.parse("cnk:lettuce"));check(!offer.satisfiedBy(wrong,net.minecraft.world.item.ItemStack.EMPTY),"Native farmer rejects another crop sharing its carrier "+id);
                check(!offer.satisfiedBy(new net.minecraft.world.item.ItemStack(crop.getItem(),64),net.minecraft.world.item.ItemStack.EMPTY),"Native farmer rejects plain item carrier "+id);
                var shortStack=crop.copyWithCount(offer.getCostA().getCount()-1);check(!offer.satisfiedBy(shortStack,net.minecraft.world.item.ItemStack.EMPTY),"Native farmer requires full crop quantity "+id);
                check(offer.take(valid,net.minecraft.world.item.ItemStack.EMPTY)&&valid.getCount()==3&&valid.has(net.minecraft.core.component.DataComponents.CUSTOM_NAME),"Native trade consumes exact crop count and preserves surplus data "+id);
                var buffer=new net.minecraft.network.RegistryFriendlyByteBuf(io.netty.buffer.Unpooled.buffer(),level.registryAccess());net.minecraft.world.item.trading.MerchantOffer.STREAM_CODEC.encode(buffer,offer);var decoded=net.minecraft.world.item.trading.MerchantOffer.STREAM_CODEC.decode(buffer);buffer.release();
                check(decoded.satisfiedBy(crop.copyWithCount(64),net.minecraft.world.item.ItemStack.EMPTY)&&Objects.equals(decoded.getBaseCostA().get(net.minecraft.core.component.DataComponents.ITEM_NAME),crop.get(net.minecraft.core.component.DataComponents.ITEM_NAME)),"Wire-decoded trade retains real crop matching and hover name "+id);
            }else{
                check(net.minecraft.world.item.ItemStack.isSameItemSameComponents(offer.getResult(),crop)&&offer.getResult().getCount()==1,"Wandering trader sells exact canonical seed/ingredient with full components "+id);
                check(offer.take(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.EMERALD,1),net.minecraft.world.item.ItemStack.EMPTY),"Wandering trader accepts source one-emerald cost "+id);
                for(int use=0;use<offer.getMaxUses();use++){check(!offer.isOutOfStock(),"Source trade remains available before its stock limit "+id);offer.increaseUses();}check(offer.isOutOfStock(),"Source wandering-trader offer exhausts at its exact stock limit "+id);offer.resetUses();if(offer.getMaxUses()==1)sampleWanderer=offer;
            }
        }
        var novice=registry.get(net.minecraft.tags.TagKey.create(net.minecraft.core.registries.Registries.VILLAGER_TRADE,net.minecraft.resources.Identifier.parse("minecraft:farmer/level_1"))).orElseThrow();
        check(novice.stream().anyMatch(h->h.is(net.minecraft.resources.Identifier.parse("minecraft:farmer/1/wheat_emerald")))&&novice.stream().anyMatch(h->h.is(net.minecraft.resources.Identifier.parse("cnk:corn"))),"Native farmer pool retains vanilla and unrelated CNK entries");
        var rice=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(stack(manifest.getAsJsonObject("items").getAsJsonObject("cnk:rice").getAsJsonObject("stack")));
        var oldJson=manifest.getAsJsonObject("items").getAsJsonObject("cnk:rice").getAsJsonObject("stack").deepCopy();oldJson.getAsJsonObject("components").getAsJsonObject("minecraft:compostable").addProperty("layers","minecraft:compostable/medium");var old=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(stack(oldJson));
        var stale=new net.minecraft.world.item.trading.ItemCost(old.getItem(),12).withComponents(builder->builder.expect(net.minecraft.core.component.DataComponents.ITEM_MODEL,old.get(net.minecraft.core.component.DataComponents.ITEM_MODEL)).expect(net.minecraft.core.component.DataComponents.ITEM_NAME,old.get(net.minecraft.core.component.DataComponents.ITEM_NAME)).expect(net.minecraft.core.component.DataComponents.COMPOSTABLE,old.get(net.minecraft.core.component.DataComponents.COMPOSTABLE)));
        var legacy=new net.minecraft.world.item.trading.MerchantOffer(stale,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.EMERALD),16,2,.05f);legacy.uses=7;legacy.demand=4;legacy.setSpecialPriceDiff(-2);var offers=new net.minecraft.world.item.trading.MerchantOffers();offers.add(legacy);handle.setOffers(offers);
        check(!legacy.satisfiedBy(rice.copyWithCount(64),net.minecraft.world.item.ItemStack.EMPTY),"Fixture reproduces stale rice compost component blocking saved farmer offer");
        p.openMerchant(farmer,true);check(legacy.satisfiedBy(rice.copyWithCount(64),net.minecraft.world.item.ItemStack.EMPTY),"Opening saved farmer repairs obsolete crop component requirements");
        // Native opening recalculates customer discounts before the event; test the repair in isolation too.
        legacy.baseCostA=stale;legacy.setSpecialPriceDiff(-2);Bukkit.getPluginManager().callEvent(new org.bukkit.event.inventory.InventoryOpenEvent(p.getOpenInventory()));
        check(legacy.getUses()==7&&legacy.getDemand()==4&&legacy.getSpecialPriceDiff()==-2&&legacy.getBaseCostA().getCount()==12&&legacy.getMaxUses()==16&&legacy.getXp()==2&&legacy.getResult().is(net.minecraft.world.item.Items.EMERALD),"Farmer repair preserves stock, demand, discounts, original price, XP and output");
        p.closeInventory();p.openMerchant(farmer,true);check(legacy.getUses()==7&&legacy.satisfiedBy(rice.copyWithCount(64),net.minecraft.world.item.ItemStack.EMPTY),"Saved offer repair is idempotent across merchant reopening");p.closeInventory();handle.restock();check(legacy.getUses()==0&&legacy.satisfiedBy(rice.copyWithCount(64),net.minecraft.world.item.ItemStack.EMPTY),"Native farmer restocking retains canonical crop requirements");
        var wanderer=world.spawn(new org.bukkit.Location(world,10.5,85,8.5),org.bukkit.entity.WanderingTrader.class);var trader=((org.bukkit.craftbukkit.entity.CraftWanderingTrader)wanderer).getHandle();var sales=new net.minecraft.world.item.trading.MerchantOffers();sales.add(sampleWanderer);trader.getOffers().clear();trader.getOffers().addAll(sales);
        p.openMerchant(wanderer,true);var menu=(net.minecraft.world.inventory.MerchantMenu)player.containerMenu;menu.getSlot(0).set(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.EMERALD,3));
        check(!menu.getSlot(2).getItem().isEmpty(),"Native wandering-trader menu presents source offer");menu.clicked(2,0,net.minecraft.world.inventory.ContainerInput.PICKUP,player);
        check(menu.getCarried().getCount()==1&&net.minecraft.world.item.ItemStack.isSameItemSameComponents(menu.getCarried(),sampleWanderer.getResult())&&menu.getSlot(0).getItem().getCount()==2,"Native merchant result click returns exact item and consumes one emerald");
        check(sampleWanderer.isOutOfStock()&&menu.getSlot(2).getItem().isEmpty(),"Native merchant menu enforces one-use wandering-trader stock");menu.setCarried(net.minecraft.world.item.ItemStack.EMPTY);menu.getSlot(0).set(net.minecraft.world.item.ItemStack.EMPTY);p.closeInventory();farmer.remove();wanderer.remove();p.getInventory().clear();
    }
    void animalFoodChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=(JavaPlugin)Bukkit.getPluginManager().getPlugin("FarmsteadFeast");JsonObject manifest;
        try(var reader=new InputStreamReader(plugin.getResource("recipes.json"),StandardCharsets.UTF_8)){manifest=JsonParser.parseReader(reader).getAsJsonObject();}catch(IOException error){throw new IllegalStateException(error);}
        var system=field(plugin,"animalFoods");var type=system.getClass();var random=net.minecraft.world.entity.Entity.class.getDeclaredField("random");random.setAccessible(true);var bindings=(Map<UUID,List<?>>)field(system,"bindings");var predicate=(java.lang.reflect.Field)field(system,"items");
        var world=Bukkit.getWorlds().getFirst();var p=player.getBukkitEntity();p.closeInventory();p.getInventory().clear();player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);player.setPos(6.5,85,8.5);
        for(var role:manifest.getAsJsonObject("animal_food").entrySet())for(var identifier:role.getValue().getAsJsonObject().getAsJsonArray("items")){
            String id=identifier.getAsString();var food=stack(manifest.getAsJsonObject("items").getAsJsonObject(id).getAsJsonObject("stack"));food.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Saved feed "+id));food.editPersistentDataContainer(data->data.set(new NamespacedKey("feed_test","keep"),org.bukkit.persistence.PersistentDataType.INTEGER,42));
            var entityType=org.bukkit.entity.EntityType.fromName(role.getKey().split(":")[1]);var entity=(org.bukkit.entity.Mob)world.spawnEntity(new org.bukkit.Location(world,8.5,85,8.5),entityType);
            var changed=bindings.get(entity.getUniqueId());check(changed!=null,"New animal is tracked for source foods "+role.getKey());
            for(var binding:changed){var goal=(net.minecraft.world.entity.ai.goal.TemptGoal)field(binding,"goal");var accepts=(java.util.function.Predicate<net.minecraft.world.item.ItemStack>)predicate.get(goal);
                check(accepts.test(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(food)),"Native temptation goal accepts canonical source food "+role.getKey()+" "+id);
                var proxy=net.minecraft.core.registries.BuiltInRegistries.ITEM.getValue(net.minecraft.resources.Identifier.parse(role.getValue().getAsJsonObject().get("proxy").getAsString()));check(accepts.test(new net.minecraft.world.item.ItemStack(proxy)),"Native temptation retains ordinary vanilla foods "+role.getKey());
                check(!accepts.test(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(stack(manifest.getAsJsonObject("items").getAsJsonObject("farmstead_feast:onion").getAsJsonObject("stack")))),"Temptation rejects unrelated food sharing a carrier "+role.getKey());
            }
            if(!Set.of("minecraft:parrot","minecraft:mooshroom").contains(role.getKey()))check(!changed.isEmpty(),"Animal keeps its original native temptation goal "+role.getKey());
            if(entity instanceof org.bukkit.entity.Animals animal&&!(entity instanceof org.bukkit.entity.Cat)&&!(entity instanceof org.bukkit.entity.Parrot)&&!(entity instanceof org.bukkit.entity.MushroomCow)){
                animal.setAdult();animal.setLoveModeTicks(0);p.getInventory().setItemInMainHand(food.asQuantity(4));
                Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,entity,org.bukkit.inventory.EquipmentSlot.HAND));
                check(animal.getLoveModeTicks()>0,"Native breeding accepts FD food "+role.getKey()+" "+id);
                check(p.getInventory().getItemInMainHand().getAmount()==3&&p.getInventory().getItemInMainHand().isSimilar(food),"Feeding consumes one and restores canonical metadata "+role.getKey()+" "+id);
                Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,entity,org.bukkit.inventory.EquipmentSlot.HAND));check(p.getInventory().getItemInMainHand().getAmount()==3,"Ready-to-breed animal does not consume more feed "+role.getKey());
                animal.setAge(-24000);animal.setLoveModeTicks(0);p.getInventory().setItemInMainHand(new ItemStack(Material.DIAMOND_AXE));p.getInventory().setItemInOffHand(food.asQuantity(2));
                Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,entity,org.bukkit.inventory.EquipmentSlot.OFF_HAND));
                check(animal.getAge()>-24000&&animal.getAge()<0,"Source food uses native baby growth "+role.getKey());check(p.getInventory().getItemInOffHand().getAmount()==1&&p.getInventory().getItemInOffHand().isSimilar(food)&&p.getInventory().getItemInMainHand().getType()==Material.DIAMOND_AXE,"Offhand feeding preserves canonical item and main-hand tool "+role.getKey());
                animal.setAdult();animal.setLoveModeTicks(0);player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);p.getInventory().setItemInMainHand(food.asQuantity(4));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,entity,org.bukkit.inventory.EquipmentSlot.HAND));check(animal.getLoveModeTicks()>0&&p.getInventory().getItemInMainHand().getAmount()==4&&p.getInventory().getItemInMainHand().isSimilar(food),"Creative feeding keeps the original stack "+role.getKey());player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
                animal.setLoveModeTicks(0);denyInteraction=true;try{Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,entity,org.bukkit.inventory.EquipmentSlot.HAND));check(animal.getLoveModeTicks()==0&&p.getInventory().getItemInMainHand().getAmount()==4,"Protected animal feeding changes nothing "+role.getKey());}finally{denyInteraction=false;}
                p.getInventory().setItemInMainHand(food.asOne());Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,entity,org.bukkit.inventory.EquipmentSlot.HAND));check(p.getInventory().getItemInMainHand().isEmpty(),"Feeding the final unit leaves an empty hand "+role.getKey());
            }else if(entity instanceof org.bukkit.entity.MushroomCow cow){
                cow.setVariant(org.bukkit.entity.MushroomCow.Variant.BROWN);cow.setAdult();var handle=(net.minecraft.world.entity.animal.cow.MushroomCow)((org.bukkit.craftbukkit.entity.CraftMob)cow).getHandle();handle.stewEffects=null;p.getInventory().setItemInMainHand(food.asQuantity(4));
                Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,cow,EquipmentSlot.HAND));var expected=role.getValue().getAsJsonObject().getAsJsonObject("stew_effects").getAsJsonObject(id);check(handle.stewEffects!=null&&handle.stewEffects.effects().size()==1,"Brown mooshroom accepts source wild flower "+id);var effect=handle.stewEffects.effects().getFirst();check(effect.effect().is(net.minecraft.resources.Identifier.parse(expected.get("id").getAsString()))&&effect.duration()==expected.get("duration").getAsInt(),"Brown mooshroom preserves original wild-flower effect and duration "+id);check(p.getInventory().getItemInMainHand().getAmount()==3&&p.getInventory().getItemInMainHand().isSimilar(food),"Wild flower feeding preserves native consumption and canonical stack "+id);
                var saved=handle.stewEffects;Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,cow,EquipmentSlot.HAND));check(p.getInventory().getItemInMainHand().getAmount()==3&&handle.stewEffects.equals(saved),"Already-fed mooshroom preserves its stew and flower stack "+id);
                p.getInventory().clear();p.getInventory().setItemInMainHand(new ItemStack(Material.BOWL,2));handle.interact(player,net.minecraft.world.InteractionHand.MAIN_HAND,net.minecraft.world.phys.Vec3.ZERO);check(handle.stewEffects==null&&Arrays.stream(p.getInventory().getContents()).filter(Objects::nonNull).anyMatch(stack->saved.equals(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(stack).get(net.minecraft.core.component.DataComponents.SUSPICIOUS_STEW_EFFECTS))),"Native milking returns source wild-flower suspicious stew "+id);
            }else if(entity instanceof org.bukkit.entity.Cat cat){
                cat.setOwner(p);cat.setHealth(1);p.getInventory().setItemInMainHand(food.asQuantity(3));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,entity,org.bukkit.inventory.EquipmentSlot.HAND));
                check(cat.getHealth()>1&&p.getInventory().getItemInMainHand().getAmount()==2&&p.getInventory().getItemInMainHand().isSimilar(food),"Raw canonical fish heals a tamed cat and restores hand data "+id);
                cat.setOwner(null);cat.setTamed(false);for(int attempt=0;attempt<64&&!cat.isTamed();attempt++){random.set(((org.bukkit.craftbukkit.entity.CraftMob)cat).getHandle(),net.minecraft.util.RandomSource.create(attempt));p.getInventory().setItemInMainHand(food.asQuantity(3));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,cat,org.bukkit.inventory.EquipmentSlot.HAND));check(p.getInventory().getItemInMainHand().getAmount()==2&&p.getInventory().getItemInMainHand().isSimilar(food),"Cat taming attempt preserves source consumption and metadata");}
                check(cat.isTamed()&&cat.getOwner().getUniqueId().equals(p.getUniqueId()),"Native cat taming works with raw fillets "+id);
            }else if(entity instanceof org.bukkit.entity.Parrot parrot){
                for(int attempt=0;attempt<64&&!parrot.isTamed();attempt++){random.set(((org.bukkit.craftbukkit.entity.CraftMob)parrot).getHandle(),net.minecraft.util.RandomSource.create(attempt));p.getInventory().setItemInMainHand(food.asQuantity(3));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,parrot,org.bukkit.inventory.EquipmentSlot.HAND));check(p.getInventory().getItemInMainHand().getAmount()==2&&p.getInventory().getItemInMainHand().isSimilar(food),"Parrot taming attempt preserves canonical seed and consumption "+id);}
                check(parrot.isTamed()&&parrot.getOwner().getUniqueId().equals(p.getUniqueId()),"Native parrot taming accepts FD seed/ingredient "+id);
            }
            p.getInventory().setItemInMainHand(stack(manifest.getAsJsonObject("items").getAsJsonObject("farmstead_feast:onion").getAsJsonObject("stack")).asQuantity(2));var wrongFood=new org.bukkit.event.player.PlayerInteractEntityEvent(p,entity,org.bukkit.inventory.EquipmentSlot.HAND);Bukkit.getPluginManager().callEvent(wrongFood);check(!wrongFood.isCancelled()&&p.getInventory().getItemInMainHand().getAmount()==2,"Unrelated custom food is not intercepted "+role.getKey());
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesUnloadEvent(entity.getChunk(),List.of(entity)));check(!bindings.containsKey(entity.getUniqueId()),"Unloading clears food hook ownership "+role.getKey());
            for(var binding:changed)check(predicate.get(field(binding,"goal"))==field(binding,"original"),"Unloading restores original native temptation predicate "+role.getKey());
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesLoadEvent(entity.getChunk(),List.of(entity)));check(bindings.containsKey(entity.getUniqueId()),"Reload restores source food hook "+role.getKey());entity.remove();check(!bindings.containsKey(entity.getUniqueId()),"Entity removal releases food hooks "+role.getKey());
        }
        var cat=world.spawn(new org.bukkit.Location(world,8.5,85,8.5),org.bukkit.entity.Cat.class);var raw=stack(manifest.getAsJsonObject("items").getAsJsonObject("cnk:cod_fillets").getAsJsonObject("stack"));int observed=tamingEvents;denyTaming=true;
        try{for(int attempt=0;attempt<32;attempt++){random.set(((org.bukkit.craftbukkit.entity.CraftMob)cat).getHandle(),net.minecraft.util.RandomSource.create(attempt));p.getInventory().setItemInMainHand(raw.asQuantity(3));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(p,cat,org.bukkit.inventory.EquipmentSlot.HAND));}check(!cat.isTamed()&&tamingEvents>observed,"Native EntityTameEvent cancellation is respected");}finally{denyTaming=false;cat.remove();}
        p.getInventory().clear();
    }
    void cratePackingChecks(JsonObject manifest){
        var world=Bukkit.getWorlds().getFirst();
        for(var value:manifest.getAsJsonArray("crates")){
            if(!value.getAsString().endsWith("_crate")&&!Set.of("rice_bag","rice_bale","straw_bale").contains(value.getAsString()))continue;
            String id="farmstead_feast:"+value.getAsString();JsonObject pack=null,unpack=null;
            for(var recipe:manifest.getAsJsonArray("recipes")){var row=recipe.getAsJsonObject();
                if(row.get("canonical_output").getAsString().equals(id))pack=row;
                if(row.getAsJsonArray("ingredient_groups").size()==1&&row.getAsJsonArray("ingredient_groups").get(0).getAsJsonArray().get(0).getAsString().equals(id))unpack=row;
            }
            check(pack!=null&&unpack!=null,"Both storage directions exist "+id);
            var matrix=matrix(pack,-1,"");for(var stack:matrix)stack.setAmount(3);
            for(int left=2;left>=0;left--){var result=Bukkit.craftItemResult(matrix,world);check(result.getResult().isSimilar(items.get(id))&&result.getResult().getAmount()==1,"Nine crop units pack into one exact crate "+id);matrix=result.getResultingMatrix();
                for(var stack:matrix)check(left==0?stack==null||stack.isEmpty():stack!=null&&stack.getAmount()==left,"Packing preserves surplus crop units "+id);
            }
            var crop=items.get(unpack.get("canonical_output").getAsString());matrix=new ItemStack[9];matrix[0]=items.get(id).asQuantity(3);
            for(int left=2;left>=0;left--){var result=Bukkit.craftItemResult(matrix,world);check(result.getResult().isSimilar(crop)&&result.getResult().getAmount()==9,"Unpacking returns nine exact canonical crops "+id);matrix=result.getResultingMatrix();
                check(left==0?matrix[0]==null||matrix[0].isEmpty():matrix[0]!=null&&matrix[0].getAmount()==left,"Unpacking consumes only one crate "+id);
            }
        }
        for(var carrier:List.of(Material.BARREL,Material.CHISELED_BOOKSHELF)){var invalid=new ItemStack[9];invalid[0]=new ItemStack(carrier);check(Bukkit.getCraftingRecipe(invalid,world)==null,"Ordinary container blocks cannot unpack into free crops "+carrier);}
    }
    void recipeBookVisualChecks(net.minecraft.server.level.ServerPlayer player,List<net.minecraft.network.protocol.Packet<?>> packets)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var visuals=field(plugin,"recipeBookVisuals");var type=visuals.getClass();
        var update=type.getDeclaredMethod("update",org.bukkit.entity.Player.class,boolean.class);update.setAccessible(true);
        var install=type.getDeclaredMethod("install",org.bukkit.entity.Player.class);install.setAccessible(true);
        var key=net.minecraft.resources.ResourceKey.<net.minecraft.world.item.crafting.Recipe<?>>create(net.minecraft.core.registries.Registries.RECIPE,net.minecraft.resources.Identifier.parse("farmstead_feast:paper/sweet_berry_cheesecake_from_slices"));
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();var manager=server.getRecipeManager();
        var displays=new ArrayList<net.minecraft.world.item.crafting.display.RecipeDisplayEntry>();manager.listDisplaysForRecipe(key,displays::add);var original=displays.getFirst();player.getRecipeBook().add(key);
        var p=player.getBukkitEntity();p.closeInventory();p.getInventory().clear();
        var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        p.getInventory().setItem(0,((ItemStack)get.invoke(plugin,"farmstead_feast:onion")).asQuantity(32));
        var channel=player.connection.connection.channel;channel.pipeline().addLast("packet_handler",new io.netty.channel.ChannelDuplexHandler());install.invoke(visuals,p);((io.netty.channel.embedded.EmbeddedChannel)channel).runPendingTasks();
        var predicted=type.getDeclaredMethod("canCraft",net.minecraft.world.item.crafting.Recipe.class,ItemStack[].class);predicted.setAccessible(true);
        check(!(boolean)predicted.invoke(null,manager.byKey(key).orElseThrow().value(),p.getInventory().getStorageContents()),"Server recipe-book matcher rejects unrelated foods sharing the slice carrier");
        for(int quantity:new int[]{0,3,4,8}){
            p.getInventory().clear();if(quantity>0){var slices=((ItemStack)get.invoke(plugin,"farmstead_feast:sweet_berry_cheesecake_slice")).asQuantity(quantity);slices.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Named slices"));p.getInventory().setItem(0,slices);}
            else p.getInventory().setItem(0,((ItemStack)get.invoke(plugin,"farmstead_feast:onion")).asQuantity(32));
            packets.clear();update.invoke(visuals,p,true);
            var entry=packets.stream().filter(packet->packet instanceof net.minecraft.network.protocol.game.ClientboundRecipeBookAddPacket).map(packet->(net.minecraft.network.protocol.game.ClientboundRecipeBookAddPacket)packet).flatMap(packet->packet.entries().stream()).filter(e->e.contents().id().equals(original.id())).findFirst().orElseThrow().contents();
            var buffer=new net.minecraft.network.RegistryFriendlyByteBuf(io.netty.buffer.Unpooled.buffer(),server.registryAccess());
            net.minecraft.world.item.crafting.display.RecipeDisplayEntry.STREAM_CODEC.encode(buffer,entry);var decoded=net.minecraft.world.item.crafting.display.RecipeDisplayEntry.STREAM_CODEC.decode(buffer);buffer.release();
            var clientContents=new net.minecraft.world.entity.player.StackedItemContents();for(var stack:p.getInventory().getStorageContents())if(stack!=null)clientContents.accountStack(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(stack));
            check(decoded.canCraft(clientContents)==(quantity>=4),"Wire-decoded vanilla recipe-book craftability follows four actual slices: "+quantity);
            check(decoded.group().equals(original.group())&&decoded.display().equals(original.display()),"Recipe-book grouping and preview remain unchanged");
        }
        p.getInventory().clear();channel.pipeline().remove("packet_handler");
    }
    void panChallengeChecks(net.minecraft.server.level.ServerPlayer player,net.minecraft.commands.CommandSourceStack source){
        var advancement=Bukkit.getAdvancement(NamespacedKey.fromString("cnk:visible/pan"));check(advancement!=null,"Original CNK Pan challenge remains present");
        var p=player.getBukkitEntity();var progress=p.getAdvancementProgress(advancement);for(String criterion:List.copyOf(progress.getAwardedCriteria()))progress.revokeCriteria(criterion);p.getInventory().clear();
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();
        var normal=Bukkit.getRecipe(NamespacedKey.fromString("farmstead_feast:pan")).getResult();p.getInventory().setItemInMainHand(normal);
        net.minecraft.advancements.triggers.CriteriaTriggers.INVENTORY_CHANGED.trigger(player,player.getInventory(),player.getMainHandItem());
        check(!progress.isDone(),"Ordinary Pan crafting cannot grant explosive CNK challenge");
        server.getCommands().performPrefixedCommand(source,"loot replace entity @s weapon.mainhand loot cnk:zzz_secret/pan");
        net.minecraft.advancements.triggers.CriteriaTriggers.INVENTORY_CHANGED.trigger(player,player.getInventory(),player.getMainHandItem());
        check(!progress.isDone(),"Ordinary Pan return/drop cannot grant explosive CNK challenge");
        server.getCommands().performPrefixedCommand(source,"loot replace entity @s weapon.mainhand loot farmstead_feast:pan/explosive");
        net.minecraft.advancements.triggers.CriteriaTriggers.INVENTORY_CHANGED.trigger(player,player.getInventory(),player.getMainHandItem());
        check(progress.isDone(),"Explosively obtained Pan grants the original CNK challenge");
        for(String name:List.of("cutting_board","stove")){
            var base=(ShapedRecipe)Bukkit.getRecipe(NamespacedKey.fromString("cnk:"+name));var alternate=(ShapedRecipe)Bukkit.getRecipe(NamespacedKey.fromString("farmstead_feast:stations/"+name));
            check(base.getGroup().equals(alternate.getGroup())&&!base.getGroup().isEmpty(),"Canonical station variants condense into one recipe-book entry: "+name);
        }
        for(String name:List.of("flint_knife","iron_knife","golden_knife","diamond_knife")){
            var base=(ShapedRecipe)Bukkit.getRecipe(NamespacedKey.fromString("cnk:"+(name.equals("flint_knife")?"stone_knife":name)));var alternate=(ShapedRecipe)Bukkit.getRecipe(NamespacedKey.fromString("farmstead_feast:"+name));
            check(base.getGroup().equals(alternate.getGroup())&&base.getCategory()==alternate.getCategory(),"Canonical knife patterns condense in the same category: "+name);
        }
    }
    Object farmerWork(Object farmers,Object node,String kind)throws ReflectiveOperationException{
        if(node.getClass().getName().equals("io.farmsteadfeast.Farmers$"+kind))return node;
        if(node instanceof net.minecraft.world.entity.ai.behavior.GateBehavior<?> gate){var list=(List<?>)((java.lang.reflect.Field)field(farmers,"entries")).get(((java.lang.reflect.Field)field(farmers,"gateEntries")).get(gate));for(var entry:list){var found=farmerWork(farmers,((net.minecraft.world.entity.ai.behavior.ShufflingList.WeightedEntry<?>)entry).getData(),kind);if(found!=null)return found;}}
        return null;
    }
    void vanillaSoupChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var type=Class.forName("io.farmsteadfeast.VanillaFoods");var ctor=type.getDeclaredConstructor(plugin.getClass());ctor.setAccessible(true);var bridge=ctor.newInstance(plugin);var normalize=type.getDeclaredMethod("normalize",ItemStack.class);normalize.setAccessible(true);
        for(var material:List.of(Material.MUSHROOM_STEW,Material.BEETROOT_SOUP,Material.RABBIT_STEW)){
            var before=new ItemStack(material);before.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Named soup"));var after=(ItemStack)normalize.invoke(bridge,before);
            check(after.getMaxStackSize()==16&&after.getAmount()==1&&after.getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME).equals(before.getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME)),"Vanilla soup gains source stack size without quantity/name loss "+material);
            check(after.equals(normalize.invoke(bridge,after)),"Soup component refresh is idempotent "+material);
            if(material==Material.RABBIT_STEW){var food=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(after).get(net.minecraft.core.component.DataComponents.FOOD);check(food.nutrition()==14&&food.saturation()==21,"Rabbit stew retains source fourteen nutrition and .75 saturation modifier");}
            var custom=before.clone();custom.setData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL,net.kyori.adventure.key.Key.key("example:soup"));check(custom.equals(normalize.invoke(bridge,custom)),"Soup refresh preserves other packs' custom models "+material);
            var world=player.getBukkitEntity().getWorld();var dropped=world.dropItem(new org.bukkit.Location(world,5,124,5),before);check(dropped.getItemStack().getMaxStackSize()==16,"Native spawned soup normalizes before pickup "+material);dropped.remove();
            var result=Bukkit.craftItemResult(material==Material.MUSHROOM_STEW?new ItemStack[]{new ItemStack(Material.BROWN_MUSHROOM),new ItemStack(Material.RED_MUSHROOM),new ItemStack(Material.BOWL),null,null,null,null,null,null}:new ItemStack[9],world).getResult();
            if(material==Material.MUSHROOM_STEW)check(result.getType()==material,"Original vanilla soup recipe remains available");
            var actor=player.getBukkitEntity();actor.getInventory().clear();actor.getInventory().setItemInMainHand(after.asQuantity(2));actor.setFoodLevel(1);actor.setSaturation(0);player.getMainHandItem().finishUsingItem(player.level(),player);
            check(actor.getInventory().getItemInMainHand().getAmount()==1&&Arrays.stream(actor.getInventory().getContents()).filter(Objects::nonNull).filter(s->s.getType()==Material.BOWL).mapToInt(ItemStack::getAmount).sum()==1,"Native stacked soup consumes one and returns one bowl "+material);
        }
        player.getBukkitEntity().getInventory().clear();
    }
    void knifeInteractionChecks(net.minecraft.server.level.ServerPlayer player)throws ReflectiveOperationException{
        var p=player.getBukkitEntity();var world=p.getWorld();var block=world.getBlockAt(5,125,5);block.getRelative(BlockFace.DOWN).setType(Material.STONE,false);
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var knife=(ItemStack)get.invoke(plugin,"cnk:iron_knife");knife.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Carving knife"));
        p.setGameMode(GameMode.SURVIVAL);p.getInventory().clear();
        for(var hand:List.of(EquipmentSlot.HAND,EquipmentSlot.OFF_HAND))for(var face:List.of(BlockFace.UP,BlockFace.NORTH,BlockFace.DOWN)){
            block.setType(Material.PUMPKIN,false);clearDrops(block.getLocation());p.getInventory().setItem(hand,knife.clone());
            denyInteraction=true;try{Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItem(hand),block,face,hand));}finally{denyInteraction=false;}
            check(block.getType()==Material.PUMPKIN&&drops(block.getLocation()).isEmpty(),"Protected pumpkin remains untouched "+hand+face);
            Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItem(hand),block,face,hand));
            check(block.getType()==Material.CARVED_PUMPKIN,"Knife carves pumpkin in either hand "+hand+face);
            check(drops(block.getLocation()).stream().filter(e->e.getItemStack().getType()==Material.PUMPKIN_SEEDS).mapToInt(e->e.getItemStack().getAmount()).sum()==4,"Carving returns exactly four seeds");
            check(p.getInventory().getItem(hand).getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME).equals(knife.getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME))&&p.getInventory().getItem(hand).getData(io.papermc.paper.datacomponent.DataComponentTypes.DAMAGE)==1,"Carving preserves canonical name and applies one tool wear");
        }
        var slice=(ItemStack)get.invoke(plugin,"farmstead_feast:cake_slice");
        for(var type:Material.values())if(type==Material.CAKE||type.name().endsWith("CANDLE_CAKE")){
            clearDrops(block.getLocation());block.setType(type,false);p.getInventory().setItemInMainHand(knife.clone());
            denyBreaking=true;try{Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),block,BlockFace.UP,EquipmentSlot.HAND));}finally{denyBreaking=false;}
            check(block.getType()==type&&drops(block.getLocation()).isEmpty(),"Protected cake does not lose a slice "+type);
            for(int bites=1;bites<=7;bites++){
                Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK,p.getInventory().getItemInMainHand(),block,BlockFace.UP,EquipmentSlot.HAND));
                check(bites==7?block.isEmpty():block.getType()==Material.CAKE&&((org.bukkit.block.data.type.Cake)block.getBlockData()).getBites()==bites,"Cake slicing retains each native bite "+type+bites);
            }
            check(drops(block.getLocation()).stream().filter(e->e.getItemStack().isSimilar(slice)).mapToInt(e->e.getItemStack().getAmount()).sum()==7,"Cake returns seven canonical slices "+type);
            check(p.getInventory().getItemInMainHand().isSimilar(knife),"Slicing does not damage knife "+type);
            if(type!=Material.CAKE)check(drops(block.getLocation()).stream().filter(e->!e.getItemStack().isSimilar(slice)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Candle cake returns exactly its candle "+type);
        }
        var victim=world.spawn(new org.bukkit.Location(world,5,126,5),org.bukkit.entity.Zombie.class);var attacker=world.spawn(new org.bukkit.Location(world,6,126,5),org.bukkit.entity.Zombie.class);attacker.getEquipment().setItemInMainHand(knife.clone());var handle=((org.bukkit.craftbukkit.entity.CraftLivingEntity)victim).getHandle();handle.setLastHurtByMob(((org.bukkit.craftbukkit.entity.CraftLivingEntity)attacker).getHandle());
        check(handle.getKillCredit()!=null,"Knockback probe uses an actual tracked attacker");
        for(var modifier:List.copyOf(victim.getAttribute(org.bukkit.attribute.Attribute.KNOCKBACK_RESISTANCE).getModifiers()))victim.getAttribute(org.bukkit.attribute.Attribute.KNOCKBACK_RESISTANCE).removeModifier(modifier);
        for(double resistance:new double[]{0,.5,1})for(boolean grounded:new boolean[]{false,true}){
            victim.getAttribute(org.bukkit.attribute.Attribute.KNOCKBACK_RESISTANCE).setBaseValue(resistance);handle.setOnGround(grounded);handle.setDeltaMovement(.2,.1,-.3);double strength=.4*(1-resistance);var velocity=victim.getVelocity();var original=new org.bukkit.util.Vector(.2/2+strength,grounded?Math.min(.4,.1/2+strength):.1,-.3/2);var delta=original.clone().subtract(velocity);
            var event=new org.bukkit.event.entity.EntityKnockbackEvent(victim,org.bukkit.event.entity.EntityKnockbackEvent.KnockbackCause.ENTITY_ATTACK,strength,delta,original);Bukkit.getPluginManager().callEvent(event);
            check(Math.abs(event.getFinalKnockback().getX()-(.2/2+.3*(1-resistance)))<1e-7,"Knife subtracts source strength before resistance "+resistance+grounded+" actual="+event.getFinalKnockback()+" velocity="+victim.getVelocity()+" weapon="+handle.getKillCredit().getMainHandItem()+" cancelled="+event.isCancelled());
            check(Math.abs(event.getFinalKnockback().getY()-(grounded?Math.min(.4,.1/2+.3*(1-resistance)):.1))<1e-7,"Knife knockback preserves ground/air vertical rule "+resistance+grounded);
            handle.setDeltaMovement(.2,.1,-.3);handle.knockback(.4,-1,0,null,0,false);
            check(Math.abs(handle.getDeltaMovement().x-(.2/2+.3*(1-resistance)))<1e-7,"Actual native knockback applies knife strength "+resistance+grounded);
        }
        victim.remove();attacker.remove();clearDrops(block.getLocation());block.setType(Material.AIR,false);block.getRelative(BlockFace.DOWN).setType(Material.AIR,false);p.getInventory().clear();
    }
    void farmerChecks()throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var farmers=field(plugin,"farmers");var world=Bukkit.getWorlds().getFirst();var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var plot=world.getBlockAt(5,120,5);for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++){plot.getRelative(x,-1,z).setType(Material.STONE,false);plot.getRelative(x,0,z).setType(Material.AIR,false);}plot.getRelative(BlockFace.DOWN).setType(Material.FARMLAND,false);
        var actor=world.spawn(plot.getLocation().add(.5,0,.5),org.bukkit.entity.Villager.class,v->{v.setProfession(org.bukkit.entity.Villager.Profession.FARMER);v.setAware(false);v.setGravity(false);});var villager=((org.bukkit.craftbukkit.entity.CraftVillager)actor).getHandle();
        var farmlandSensor=new net.minecraft.world.entity.ai.sensing.SecondaryPoiSensor();var sense=farmlandSensor.getClass().getDeclaredMethod("doTick",net.minecraft.server.level.ServerLevel.class,net.minecraft.world.entity.npc.villager.Villager.class);sense.setAccessible(true);sense.invoke(farmlandSensor,level,villager);check(villager.getBrain().hasMemoryValue(net.minecraft.world.entity.ai.memory.MemoryModuleType.SECONDARY_JOB_SITE),"Native farmer sensor recognizes nearby physical farmland");
        var track=farmers.getClass().getDeclaredMethod("track",org.bukkit.craftbukkit.entity.CraftVillager.class);track.setAccessible(true);track.invoke(farmers,actor);check(((Map<?,?>)field(farmers,"bindings")).containsKey(actor.getUniqueId()),"Actual farmer brain receives canonical seed adapters");
        Object installed=null,fertilizer=null;for(var activityMap:((Map<?,?>)((java.lang.reflect.Field)field(farmers,"activities")).get(villager.getBrain())).values())for(var set:((Map<?,?>)activityMap).values())for(var node:(Set<?>)set){var found=farmerWork(farmers,node,"Work");if(found!=null)installed=found;found=farmerWork(farmers,node,"Fertilize");if(found!=null)fertilizer=found;}check(installed!=null&&fertilizer!=null,"Canonical farming replaces actual weighted native harvest and bonemeal behaviors");
        var fertilize=(net.minecraft.world.entity.ai.behavior.UseBonemeal)fertilizer;
        var work=(net.minecraft.world.entity.ai.behavior.HarvestFarmland)installed;var cooldown=net.minecraft.world.entity.ai.behavior.HarvestFarmland.class.getDeclaredField("nextOkStartTime");cooldown.setAccessible(true);var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();var source=server.createCommandSourceStack().withSuppressedOutput();var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("cnk.age");
        for(String kind:List.of("cabbage","onion","tomato","lantern")){
            plot.setType(Material.AIR,false);clearDrops(plot.getLocation());villager.getInventory().clearContent();String id=kind.equals("lantern")?"farmstead_feast:lantern_fruit_seeds":(kind.equals("tomato")||kind.equals("lantern"))?"cnk:tomato_seeds":kind.equals("cabbage")?"farmstead_feast:cabbage_seeds":"farmstead_feast:onion";var seeds=((ItemStack)get.invoke(plugin,id)).asQuantity(3);seeds.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Village seed stock"));var original=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(seeds);villager.getInventory().setItem(0,original.copy());
            villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.LOOK_TARGET);villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.WALK_TARGET);cooldown.setLong(work,0);check(work.tryStart(level,villager,level.getGameTime()),"Native work selects empty farmland with canonical "+kind);denyFarmerChange=true;try{work.tickOrStop(level,villager,level.getGameTime()+1);}finally{denyFarmerChange=false;}check(plot.isEmpty()&&villager.getInventory().getItem(0).getCount()==3&&net.minecraft.world.item.ItemStack.isSameItemSameComponents(original,villager.getInventory().getItem(0)),"Cancelled native planting preserves named seed stack "+kind);
            work.tickOrStop(level,villager,level.getGameTime()+2);check(villager.getInventory().getItem(0).getCount()==2&&net.minecraft.world.item.ItemStack.isSameItemSameComponents(original,villager.getInventory().getItem(0)),"Native planting consumes one canonical seed and restores metadata "+kind);
            var crop=world.getNearbyEntities(plot.getLocation().add(.5,0,.5),.2,.2,.2).stream().filter(e->e instanceof org.bukkit.entity.ItemDisplay&&e.getScoreboardTags().contains("cnk.crop")).findFirst().orElseThrow();check(plot.getType()==((kind.equals("tomato")||kind.equals("lantern"))?Material.WHEAT:Material.PUMPKIN_STEM),"Native farmer plants the canonical crop sensor "+kind);work.doStop(level,villager,level.getGameTime()+3);
            var meal=new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BONE_MEAL,3);meal.set(net.minecraft.core.component.DataComponents.CUSTOM_NAME,net.minecraft.network.chat.Component.literal("Village fertilizer"));villager.getInventory().setItem(1,meal.copy());villager.tickCount=((villager.tickCount/10)+17)*10;villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.LOOK_TARGET);villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.WALK_TARGET);check(fertilize.tryStart(level,villager,level.getGameTime()),"Actual native bonemeal control selects canonical seedling "+kind);var originalBacking=plot.getBlockData();denyFarmerGrowth=true;try{fertilize.tickOrStop(level,villager,level.getGameTime()+1);}finally{denyFarmerGrowth=false;}check(objective.getScore(crop.getUniqueId().toString()).getScore()==0&&plot.getBlockData().equals(originalBacking),"Denied NPC bonemeal preserves canonical stage and sensor "+kind);check(villager.getInventory().getItem(1).getCount()==2,"NPC bonemeal keeps native consumption on rejected growth "+kind);
            fertilize.tickOrStop(level,villager,level.getGameTime()+42);int grown=objective.getScore(crop.getUniqueId().toString()).getScore();check(grown>=((kind.equals("tomato")||kind.equals("lantern"))?1:2)&&grown<=((kind.equals("tomato")||kind.equals("lantern"))?4:5),"Accepted NPC bonemeal uses source crop-specific growth "+kind);check(plot.getBlockData().equals(originalBacking)&&villager.getInventory().getItem(1).getCount()==1&&net.minecraft.world.item.ItemStack.isSameItemSameComponents(meal,villager.getInventory().getItem(1)),"NPC bonemeal restores hidden backing and named fertilizer metadata "+kind);fertilize.doStop(level,villager,level.getGameTime()+43);villager.getInventory().setItem(1,net.minecraft.world.item.ItemStack.EMPTY);
            objective.getScore(crop.getUniqueId().toString()).setScore(7);villager.tickCount+=160;villager.getInventory().setItem(1,meal.copyWithCount(1));villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.LOOK_TARGET);villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.WALK_TARGET);check(!fertilize.tryStart(level,villager,level.getGameTime())&&villager.getInventory().getItem(1).getCount()==1,"Native NPC bonemeal skips mature canonical crop "+kind);villager.getInventory().setItem(1,net.minecraft.world.item.ItemStack.EMPTY);
            villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.LOOK_TARGET);villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.WALK_TARGET);cooldown.setLong(work,0);check(work.tryStart(level,villager,level.getGameTime()),"Native farmer recognizes mature canonical crop "+kind);var backing=plot.getBlockData();denyFarmerChange=true;try{work.tickOrStop(level,villager,level.getGameTime()+1);}finally{denyFarmerChange=false;}check(crop.isValid()&&plot.getBlockData().equals(backing)&&drops(plot.getLocation()).isEmpty(),"Cancelled harvest restores hidden sensor and preserves crop "+kind);
            work.tickOrStop(level,villager,level.getGameTime()+2);check(!crop.isValid()&&plot.isEmpty(),"Native farmer harvest removes canonical crop without a phantom sensor "+kind);check(!drops(plot.getLocation()).isEmpty()&&drops(plot.getLocation()).stream().noneMatch(e->Set.of(Material.WHEAT,Material.WHEAT_SEEDS,Material.PUMPKIN_SEEDS,Material.PUMPKIN).contains(e.getItemStack().getType())),"Native farmer harvest drops canonical produce without backing wheat/fruit "+kind);work.doStop(level,villager,level.getGameTime()+3);clearDrops(plot.getLocation());
        }
        villager.getInventory().clearContent();villager.getInventory().setItem(0,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.WHEAT_SEEDS,2));villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.LOOK_TARGET);villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.WALK_TARGET);cooldown.setLong(work,0);check(work.tryStart(level,villager,level.getGameTime()),"Extended farmer still selects ordinary vanilla planting");work.tickOrStop(level,villager,level.getGameTime()+1);check(plot.getType()==Material.WHEAT&&villager.getInventory().getItem(0).getCount()==1&&world.getNearbyEntities(plot.getLocation().add(.5,0,.5),.2,.2,.2).stream().noneMatch(e->e.getScoreboardTags().contains("cnk.crop")),"Ordinary native seed remains an ordinary wheat crop");work.doStop(level,villager,level.getGameTime()+2);plot.setType(Material.AIR,false);
        var oldGrief=world.getGameRuleValue(org.bukkit.GameRule.MOB_GRIEFING);world.setGameRule(org.bukkit.GameRule.MOB_GRIEFING,false);villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.LOOK_TARGET);villager.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.WALK_TARGET);cooldown.setLong(work,0);try{check(!work.tryStart(level,villager,level.getGameTime()),"Extended farmer preserves native mob-griefing restriction");}finally{world.setGameRule(org.bukkit.GameRule.MOB_GRIEFING,oldGrief);}
        villager.getInventory().clearContent();var pickup=net.minecraft.world.entity.npc.villager.Villager.class.getDeclaredMethod("pickUpItem",net.minecraft.server.level.ServerLevel.class,net.minecraft.world.entity.item.ItemEntity.class);pickup.setAccessible(true);var seeds=((ItemStack)get.invoke(plugin,"farmstead_feast:cabbage_seeds")).asQuantity(4);seeds.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Gathered seeds"));var dropped=world.dropItem(plot.getLocation().add(.5,.1,.5),seeds);dropped.setPickupDelay(0);var nativeDrop=(net.minecraft.world.entity.item.ItemEntity)((org.bukkit.craftbukkit.entity.CraftEntity)dropped).getHandle();check(villager.wantsToPickUp(level,nativeDrop.getItem()),"Native canonical villager-food components already make these seeds gatherable");denyFarmerPickup=true;try{pickup.invoke(villager,level,nativeDrop);}finally{denyFarmerPickup=false;}check(dropped.isValid()&&dropped.getItemStack().getAmount()==4&&villager.getInventory().isEmpty(),"Canonical seed pickup honors native protection");pickup.invoke(villager,level,nativeDrop);check(!dropped.isValid()&&villager.getInventory().getItem(0).getCount()==4&&org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(villager.getInventory().getItem(0)).isSimilar(seeds),"Accepted farmer seed pickup preserves exact named stack");
        check(!villager.wantsToPickUp(level,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.POISONOUS_POTATO,3)),"Shared poisonous-potato carrier has no broad seed pickup behavior");actor.remove();plot.setType(Material.AIR,false);clearDrops(plot.getLocation());
    }
    void applyComparator(Object bridge,Block block)throws ReflectiveOperationException{
        var target=((Map<?,?>)field(bridge,"targets")).get(block);check(target!=null,"Owned comparator has a pending/native binding");setField(target,"due",Bukkit.getCurrentTick());var watch=bridge.getClass().getDeclaredMethod("watch",Block.class);watch.setAccessible(true);watch.invoke(bridge,block);
    }
    void comparatorChecks()throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var bridge=field(plugin,"comparators");var type=bridge.getClass();var put=type.getDeclaredMethod("put",Block.class,int.class);put.setAccessible(true);var remove=type.getDeclaredMethod("remove",Block.class);remove.setAccessible(true);var watch=type.getDeclaredMethod("watch",Block.class);watch.setAccessible(true);var fullness=type.getDeclaredMethod("fullness",ItemStack[].class);fullness.setAccessible(true);
        var fixtureWorld=Bukkit.getWorlds().getFirst();var corner=fixtureWorld.getBlockAt(3199,115,3199);corner.setType(Material.STONE,false);put.invoke(bridge,corner,0);
        check(!fixtureWorld.isChunkLoaded(200,199),"Comparator removal fixture has an unloaded adjacent chunk");remove.invoke(bridge,corner);
        check(!fixtureWorld.isChunkLoaded(200,199),"Removing a virtual source during an entity callback performs no neighbor chunk load");var tick=type.getDeclaredMethod("tick");tick.setAccessible(true);tick.invoke(bridge);
        check(!fixtureWorld.isChunkLoaded(200,199),"Deferred comparator restoration scans only loaded neighbors");corner.setType(Material.AIR,false);
        check((int)fullness.invoke(null,(Object)new ItemStack[9])==0,"Empty source inventory has comparator signal zero");var stacks=new ItemStack[9];Arrays.fill(stacks,new ItemStack(Material.WHEAT,64));check((int)fullness.invoke(null,(Object)stacks)==15,"All nine source inventory slots give signal15");check((int)fullness.invoke(null,(Object)new ItemStack[]{new ItemStack(Material.DIAMOND_AXE)})==15,"Unstackable cutting-board tool fills the one-slot inventory");
        var world=Bukkit.getWorlds().getFirst();var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var source=world.getBlockAt(8,115,8);source.setType(Material.AIR,false);var block=source.getRelative(BlockFace.EAST);block.getRelative(BlockFace.DOWN).setType(Material.STONE,false);var at=new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ());var state=net.minecraft.world.level.block.Blocks.COMPARATOR.defaultBlockState().setValue(net.minecraft.world.level.block.ComparatorBlock.FACING,net.minecraft.core.Direction.WEST);level.setBlock(at,state,3);var be=(net.minecraft.world.level.block.entity.ComparatorBlockEntity)level.getBlockEntity(at);
        var nativeTick=net.minecraft.world.level.block.ComparatorBlock.class.getDeclaredMethod("tick",net.minecraft.world.level.block.state.BlockState.class,net.minecraft.server.level.ServerLevel.class,net.minecraft.core.BlockPos.class,net.minecraft.util.RandomSource.class);nativeTick.setAccessible(true);
        for(int signal=0;signal<=15;signal++){
            put.invoke(bridge,source,signal);watch.invoke(bridge,block);if(signal>0){var pending=((Map<?,?>)field(bridge,"targets")).get(block);check((int)field(pending,"due")==Bukkit.getCurrentTick()+2,"Signal change waits exactly two native ticks");check(be.getOutputSignal()==signal-1,"No comparator output changes before its delay");}applyComparator(bridge,block);check(be.getOutputSignal()==signal&&level.getBlockState(at).getSignal(level,at,net.minecraft.core.Direction.WEST)==signal,"Native comparator exposes source signal "+signal);
            if(signal>0){nativeTick.invoke(net.minecraft.world.level.block.Blocks.COMPARATOR,level.getBlockState(at),level,at,level.getRandom());check(be.getOutputSignal()==signal&&level.getBlockState(at).getValue(net.minecraft.world.level.block.ComparatorBlock.POWERED),"Native carrier refresh cannot erase virtual output "+signal);}
        }
        var sideAt=at.north();world.getBlockAt(sideAt.getX(),sideAt.getY()-1,sideAt.getZ()).setType(Material.STONE,false);var sideState=state.setValue(net.minecraft.world.level.block.ComparatorBlock.FACING,net.minecraft.core.Direction.NORTH).setValue(net.minecraft.world.level.block.ComparatorBlock.POWERED,true);level.setBlock(sideAt,sideState,3);((net.minecraft.world.level.block.entity.ComparatorBlockEntity)level.getBlockEntity(sideAt)).setOutputSignal(7);
        level.setBlock(at,level.getBlockState(at).setValue(net.minecraft.world.level.block.ComparatorBlock.MODE,net.minecraft.world.level.block.state.properties.ComparatorMode.SUBTRACT),2);watch.invoke(bridge,block);applyComparator(bridge,block);check(be.getOutputSignal()==8,"Subtract mode subtracts actual native side input");
        put.invoke(bridge,source,6);applyComparator(bridge,block);check(be.getOutputSignal()==0,"Stronger side input suppresses virtual comparator output");world.getBlockAt(sideAt.getX(),sideAt.getY(),sideAt.getZ()).setType(Material.AIR,false);level.setBlock(at,state,2);put.invoke(bridge,source,9);denyVirtualPower=true;try{applyComparator(bridge,block);}finally{denyVirtualPower=false;}check(!level.getBlockState(at).getValue(net.minecraft.world.level.block.ComparatorBlock.POWERED),"Native redstone protection can reject virtual power-on");applyComparator(bridge,block);check(be.getOutputSignal()==9&&level.getBlockState(at).getValue(net.minecraft.world.level.block.ComparatorBlock.POWERED),"Accepted virtual power-on recovers after protection");
        remove.invoke(bridge,source);nativeTick.invoke(net.minecraft.world.level.block.Blocks.COMPARATOR,level.getBlockState(at),level,at,level.getRandom());check(be.getOutputSignal()==0&&!level.getBlockState(at).getValue(net.minecraft.world.level.block.ComparatorBlock.POWERED),"Removing virtual source restores native comparator behavior");block.setType(Material.STONE,false);var through=block.getRelative(BlockFace.EAST);through.getRelative(BlockFace.DOWN).setType(Material.STONE,false);var throughAt=at.east();level.setBlock(throughAt,state,3);put.invoke(bridge,source,5);applyComparator(bridge,through);check(((net.minecraft.world.level.block.entity.ComparatorBlockEntity)level.getBlockEntity(throughAt)).getOutputSignal()==5,"Comparator reads virtual inventory through one solid conductor");remove.invoke(bridge,source);block.setType(Material.AIR,false);through.setType(Material.AIR,false);
        var delayedSource=world.getBlockAt(12,116,12);delayedSource.setType(Material.AIR,false);var delayed=delayedSource.getRelative(BlockFace.EAST);delayed.getRelative(BlockFace.DOWN).setType(Material.STONE,false);var delayedAt=new net.minecraft.core.BlockPos(delayed.getX(),delayed.getY(),delayed.getZ());level.setBlock(delayedAt,state,3);
        Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{try{put.invoke(bridge,delayedSource,8);}catch(ReflectiveOperationException error){throw new IllegalStateException(error);}}),1);
        Bukkit.getScheduler().runTaskLater(this,()->guarded(()->check(((net.minecraft.world.level.block.entity.ComparatorBlockEntity)level.getBlockEntity(delayedAt)).getOutputSignal()==0,"Actual scheduler keeps virtual comparator off before two ticks")),2);
        Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{check(((net.minecraft.world.level.block.entity.ComparatorBlockEntity)level.getBlockEntity(delayedAt)).getOutputSignal()==8,"Actual native scheduler applies virtual comparator after two ticks");try{remove.invoke(bridge,delayedSource);}catch(ReflectiveOperationException error){throw new IllegalStateException(error);}delayed.setType(Material.AIR,false);comparatorDelayDone=true;}),4);
    }
    void ovenAutomationChecks(Object oven,Block block)throws ReflectiveOperationException{
        var level=((org.bukkit.craftbukkit.CraftWorld)block.getWorld()).getHandle();var pos=new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ());var endpoint=net.minecraft.world.level.block.entity.HopperBlockEntity.getContainerAt(level,pos);check(endpoint==field(oven,"endpoint"),"Native hopper lookup finds the authoritative Camp Oven endpoint");var sided=(net.minecraft.world.WorldlyContainer)endpoint;
        for(var face:net.minecraft.core.Direction.values())for(int slot=0;slot<27;slot++){
            boolean ingredient=List.of(1,2,3,10,11,12).contains(slot);check(sided.canPlaceItemThroughFace(slot,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL),face)==(face==net.minecraft.core.Direction.UP?ingredient:slot==23),"Source sided Camp Oven insertion face/slot "+face+"/"+slot);
            check(sided.canTakeItemThroughFace(slot,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL),face)==(face==net.minecraft.core.Direction.UP?ingredient:slot==25),"Source sided Camp Oven extraction face/slot "+face+"/"+slot);
        }
        var inventory=((InventoryHolder)oven).getInventory();for(int slot:new int[]{1,2,3,10,11,12,23,25})inventory.setItem(slot,null);setField(oven,"meal",null);
        var above=block.getRelative(BlockFace.UP);above.setType(Material.HOPPER,false);var abovePos=pos.above();var top=(net.minecraft.world.level.block.entity.HopperBlockEntity)level.getBlockEntity(abovePos);top.setItem(0,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.WHEAT,3));top.setCooldown(0);denyBoardTransfer=true;try{net.minecraft.world.level.block.entity.HopperBlockEntity.pushItemsTick(level,abovePos,level.getBlockState(abovePos),top);}finally{denyBoardTransfer=false;}check(inventory.getItem(1)==null&&top.getItem(0).getCount()==3,"Cancelled native hopper input preserves Camp Oven and source");top.setCooldown(0);net.minecraft.world.level.block.entity.HopperBlockEntity.pushItemsTick(level,abovePos,level.getBlockState(abovePos),top);check(inventory.getItem(1).getAmount()==1&&top.getItem(0).getCount()==2,"Native top hopper inserts into ingredient matrix");check(top.cooldownTime==8,"Camp Oven transfer uses native hopper cooldown");
        var side=block.getRelative(BlockFace.WEST);side.setType(Material.HOPPER,false);var facing=(org.bukkit.block.data.Directional)side.getBlockData();facing.setFacing(BlockFace.EAST);side.setBlockData(facing,false);var sidePos=pos.west();var feeder=(net.minecraft.world.level.block.entity.HopperBlockEntity)level.getBlockEntity(sidePos);feeder.setItem(0,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BOWL,3));feeder.setCooldown(0);net.minecraft.world.level.block.entity.HopperBlockEntity.pushItemsTick(level,sidePos,level.getBlockState(sidePos),feeder);check(inventory.getItem(23).getAmount()==1&&feeder.getItem(0).getCount()==2,"Native side hopper fills serving-container slot only");
        var below=block.getRelative(BlockFace.DOWN);below.setType(Material.HOPPER,false);var lower=(net.minecraft.world.level.block.entity.HopperBlockEntity)level.getBlockEntity(pos.below());inventory.setItem(25,new ItemStack(Material.BREAD,2));denyBoardTransfer=true;try{net.minecraft.world.level.block.entity.HopperBlockEntity.suckInItems(level,lower);}finally{denyBoardTransfer=false;}check(inventory.getItem(25).getAmount()==2&&lower.isEmpty(),"Cancelled native Camp Oven extraction conserves served output");net.minecraft.world.level.block.entity.HopperBlockEntity.suckInItems(level,lower);check(inventory.getItem(25).getAmount()==1&&lower.getItem(0).getCount()==1&&inventory.getItem(1).getAmount()==1&&inventory.getItem(23).getAmount()==1,"Native bottom hopper extracts served output and retains inputs/container");
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var signals=(Map<?,?>)field(field(plugin,"comparators"),"sources");check(signals.get(block).equals(1),"Actual Camp Oven hopper contents publish signal1 without counting filler slots");setField(oven,"meal",new ItemStack(Material.BREAD,64));endpoint.setChanged();check(signals.get(block).equals(2),"Camp Oven comparator includes its full internal meal buffer among nine source slots");setField(oven,"meal",null);
        for(int slot:new int[]{1,2,3,10,11,12,23,25})inventory.setItem(slot,null);above.setType(Material.AIR,false);side.setType(Material.AIR,false);below.setType(Material.STONE,false);
    }
    void boardManualChecks(net.minecraft.server.level.ServerPlayer actor)throws ReflectiveOperationException{
        var player=actor.getBukkitEntity();var world=player.getWorld();var target=world.getBlockAt(6,105,6);target.setType(Material.AIR,false);target.getRelative(BlockFace.DOWN).setType(Material.STONE,false);
        var board=world.spawn(target.getLocation().add(.5,.5,.5),org.bukkit.entity.ItemDisplay.class);board.addScoreboardTag("cnk.cutting_board");var interaction=world.spawn(board.getLocation(),org.bukkit.entity.Interaction.class);board.addPassenger(interaction);
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var field=plugin.getClass().getDeclaredField("cuttingBoards");field.setAccessible(true);var boards=field.get(plugin);var track=boards.getClass().getDeclaredMethod("track",org.bukkit.entity.ItemDisplay.class);track.setAccessible(true);track.invoke(boards,board);
        var game=player.getGameMode();player.setGameMode(GameMode.SURVIVAL);var named=new ItemStack(Material.OAK_LOG,7);named.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Hand ingredients"));player.getInventory().setItemInMainHand(named);
        denyInteraction=true;try{Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(player,interaction,EquipmentSlot.HAND));}finally{denyInteraction=false;}check(player.getInventory().getItemInMainHand().getAmount()==7&&board.getPassengers().size()==1,"Protected manual board insertion preserves hand and empty board");
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(player,interaction,EquipmentSlot.HAND));var stored=board.getPassengers().stream().filter(e->e instanceof org.bukkit.entity.ItemDisplay).map(e->(org.bukkit.entity.ItemDisplay)e).findFirst().orElseThrow();check(player.getInventory().getItemInMainHand().getAmount()==6&&stored.getItemStack().getAmount()==1&&stored.getItemStack().isSimilar(named),"Manual insertion stores the actual whole named stack");
        player.getInventory().setItemInMainHand(named.asQuantity(60));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(player,interaction,EquipmentSlot.HAND));check(stored.getItemStack().getAmount()==1&&player.getInventory().getItemInMainHand().getAmount()==60,"Matching manual insertion merges only up to board capacity and returns surplus");stored.remove();
        check(((Map<?,?>)field(field(plugin,"comparators"),"sources")).get(target).equals(1),"Actual single-item cutting-board publishes signal15");
        player.setGameMode(GameMode.CREATIVE);player.getInventory().setItemInMainHand(named);Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(player,interaction,EquipmentSlot.HAND));stored=board.getPassengers().stream().filter(e->e instanceof org.bukkit.entity.ItemDisplay).map(e->(org.bukkit.entity.ItemDisplay)e).findFirst().orElseThrow();check(player.getInventory().getItemInMainHand().getAmount()==7&&stored.getItemStack().getAmount()==1,"Creative insertion retains the held stack");stored.remove();
        player.setGameMode(GameMode.SURVIVAL);var previousPosition=player.getLocation();player.teleport(board.getLocation().add(0,0,-2));
        player.getInventory().setItemInMainHand(new ItemStack(Material.CHICKEN,4));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(player,interaction,EquipmentSlot.HAND));
        check(player.getInventory().getItemInMainHand().getAmount()==3,"Stack insertion reserves exactly one cutting ingredient");
        var itemFactory=plugin.getClass().getDeclaredMethod("item",String.class);itemFactory.setAccessible(true);player.getInventory().setItemInMainHand((ItemStack)itemFactory.invoke(plugin,"cnk:iron_knife"));
        var rightKnife=new org.bukkit.event.player.PlayerInteractEntityEvent(player,interaction,EquipmentSlot.HAND);Bukkit.getPluginManager().callEvent(rightKnife);check(rightKnife.isCancelled()&&board.getPassengers().stream().anyMatch(e->e instanceof org.bukkit.entity.ItemDisplay),"Right-click knife does not cut the stored ingredient");
        interaction.addScoreboardTag("cnk.cutting_board_interaction");((net.minecraft.world.entity.Interaction)((org.bukkit.craftbukkit.entity.CraftEntity)interaction).getHandle()).skipAttackInteraction(actor);check(board.getPassengers().stream().noneMatch(e->e instanceof org.bukkit.entity.ItemDisplay)&&drops(board.getLocation()).stream().noneMatch(e->e.getItemStack().getType()==Material.CHICKEN),"Real native Interaction attack produces cut output, never returns the original chicken");var cutlets=(ItemStack)itemFactory.invoke(plugin,"cnk:chicken_cutlets");check(drops(board.getLocation()).stream().filter(e->e.getItemStack().isSimilar(cutlets)).mapToInt(e->e.getItemStack().getAmount()).sum()==2,"Actual left-click yields two canonical chicken cutlets from one chicken");
        player.getInventory().setItemInMainHand(new ItemStack(Material.OAK_LOG,4));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(player,interaction,EquipmentSlot.HAND));player.getInventory().setItemInMainHand(new ItemStack(Material.DIAMOND_AXE));
        clearDrops(board.getLocation());player.addScoreboardTag("cnk.interact_cutting_board");try{Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"execute as "+interaction.getUniqueId()+" at @s run function cnk:cutting_board/interact/on_interaction");}finally{player.removeScoreboardTag("cnk.interact_cutting_board");}
        var bark=(ItemStack)itemFactory.invoke(plugin,"farmstead_feast:tree_bark");check(drops(board.getLocation()).stream().anyMatch(e->e.getItemStack().getType()==Material.STRIPPED_OAK_LOG&&e.getItemStack().getAmount()==1)&&drops(board.getLocation()).stream().anyMatch(e->e.getItemStack().isSimilar(bark)),"Axe right-click strips exactly one log and produces tree bark");clearDrops(board.getLocation());
        player.getInventory().setItemInMainHand((ItemStack)itemFactory.invoke(plugin,"farmstead_feast:non_hatchable_dragon_egg"));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(player,interaction,EquipmentSlot.HAND));player.getInventory().setItemInMainHand(new ItemStack(Material.NETHER_STAR));
        player.addScoreboardTag("cnk.interact_cutting_board");try{Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"execute as "+interaction.getUniqueId()+" at @s run function cnk:cutting_board/interact/on_interaction");}finally{player.removeScoreboardTag("cnk.interact_cutting_board");}
        var liquid=(ItemStack)itemFactory.invoke(plugin,"farmstead_feast:liquid_dragon_egg");var shell=(ItemStack)itemFactory.invoke(plugin,"farmstead_feast:half_dragon_egg_shell");
        check(drops(board.getLocation()).stream().filter(e->e.getItemStack().isSimilar(liquid)).mapToInt(e->e.getItemStack().getAmount()).sum()==1&&drops(board.getLocation()).stream().filter(e->e.getItemStack().isSimilar(shell)).mapToInt(e->e.getItemStack().getAmount()).sum()==1,"Real Nether Star board interaction yields one liquid egg and one shell");check(player.getInventory().getItemInMainHand().getType()==Material.NETHER_STAR&&player.getInventory().getItemInMainHand().getAmount()==1,"Dragon egg preparation retains its reusable Nether Star");
        clearDrops(board.getLocation());player.teleport(previousPosition);
        player.setGameMode(GameMode.SURVIVAL);player.setSneaking(true);player.getInventory().setItemInMainHand(new ItemStack(Material.DIAMOND_PICKAXE));Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEntityEvent(player,interaction,EquipmentSlot.HAND));stored=board.getPassengers().stream().filter(e->e instanceof org.bukkit.entity.ItemDisplay).map(e->(org.bukkit.entity.ItemDisplay)e).findFirst().orElseThrow();check(player.getInventory().getItemInMainHand().isEmpty()&&stored.getScoreboardTags().contains("farmstead_feast.board_carved")&&Math.abs(stored.getTransformation().getTranslation().y()+.27f)<.001,"Sneaking embeds a recoverable tool with the source carved pose");
        player.setGameMode(GameMode.CREATIVE);player.getInventory().clear();var pick=new io.papermc.paper.event.player.PlayerPickEntityEvent(player,interaction,new ItemStack(Material.AIR),false,0,-1);Bukkit.getPluginManager().callEvent(pick);check(pick.isCancelled()&&player.getInventory().getItemInMainHand().isSimilar(Bukkit.getRecipe(NamespacedKey.fromString("cnk:cutting_board")).getResult())&&stored.isValid(),"Board pick returns canonical empty board without consuming stored tool");
        var bridge=Class.forName("io.farmsteadfeast.EntityPicks",true,plugin.getClass().getClassLoader()).getDeclaredMethod("pick",org.bukkit.entity.Player.class,net.minecraft.network.protocol.game.ServerboundPickItemFromEntityPacket.class);bridge.setAccessible(true);
        var packet=new net.minecraft.network.protocol.game.ServerboundPickItemFromEntityPacket(interaction.getEntityId(),false);var previous=actor.position();actor.setPos(6.5,105,5.5);player.getInventory().clear();
        var nativeTarget=((org.bukkit.craftbukkit.entity.CraftEntity)interaction).getHandle();check(nativeTarget.getPickResult()==null||nativeTarget.getPickResult().isEmpty(),"Native Interaction has no pick result and Paper would omit its event");
        bridge.invoke(null,player,packet);check(player.getInventory().getItemInMainHand().isSimilar(Bukkit.getRecipe(NamespacedKey.fromString("cnk:cutting_board")).getResult()),"Real entity-pick packet bridge reaches canonical board handler");
        player.getInventory().clear();actor.setPos(60,105,60);bridge.invoke(null,player,packet);check(player.getInventory().getItemInMainHand().isEmpty(),"Entity-pick packet bridge rejects targets outside native reach");
        actor.setPos(previous);
        player.setSneaking(false);stored.remove();interaction.remove();board.remove();player.getInventory().clear();player.setGameMode(game);
    }
    boolean boardLifecycleDone;
    void boardLifecycleChecks()throws ReflectiveOperationException{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var boards=field(plugin,"cuttingBoards");var containers=(Map<?,?>)field(boards,"containers");
        var world=Bukkit.getWorlds().getFirst();var board=world.spawn(new org.bukkit.Location(world,5.5,130.5,5.5),org.bukkit.entity.ItemDisplay.class);board.addScoreboardTag("cnk.cutting_board");
        Bukkit.getPluginManager().callEvent(new com.destroystokyo.paper.event.entity.EntityAddToWorldEvent(board,world));
        check(!containers.containsKey(board.getUniqueId()),"Board entity callback does not reenter native entity-section insertion");
        Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{
            var endpoint=(net.minecraft.world.entity.Entity)containers.get(board.getUniqueId());check(endpoint!=null&&!endpoint.isRemoved(),"Board endpoint is created after native section transition completes");
            board.remove();check(!endpoint.isRemoved(),"Board removal callback defers native endpoint removal");
            Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{check(endpoint.isRemoved()&&!containers.containsKey(board.getUniqueId()),"Deferred board cleanup removes the endpoint and tracking entry");boardLifecycleDone=true;}),2);
        }),2);
    }
    void cuttingDispenserChecks(){
        var world=Bukkit.getWorlds().getFirst();var target=world.getBlockAt(5,101,5);target.setType(Material.AIR,false);target.getRelative(BlockFace.DOWN).setType(Material.STONE,false);
        var board=world.spawn(target.getLocation().add(.5,.5,.5),org.bukkit.entity.ItemDisplay.class);board.addScoreboardTag("cnk.cutting_board");
        try{var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var field=plugin.getClass().getDeclaredField("cuttingBoards");field.setAccessible(true);var boards=field.get(plugin);var track=boards.getClass().getDeclaredMethod("track",org.bukkit.entity.ItemDisplay.class);track.setAccessible(true);track.invoke(boards,board);}catch(ReflectiveOperationException error){throw new IllegalStateException(error);}
        var dispenser=target.getRelative(BlockFace.WEST);dispenser.setType(Material.DISPENSER,false);var state=(org.bukkit.block.data.Directional)dispenser.getBlockData();state.setFacing(BlockFace.EAST);dispenser.setBlockData(state,false);var inventory=((org.bukkit.block.Dispenser)dispenser.getState()).getInventory();
        var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();var pos=new net.minecraft.core.BlockPos(dispenser.getX(),dispenser.getY(),dispenser.getZ());var nativeDispenser=(net.minecraft.world.level.block.DispenserBlock)net.minecraft.world.level.block.Blocks.DISPENSER;
        for(int scenario=0;scenario<6;scenario++){
            var input=world.spawn(board.getLocation(),org.bukkit.entity.ItemDisplay.class);input.addScoreboardTag("cnk.cutting_board_item");input.setItemStack(new ItemStack(scenario==0?Material.SALMON:Material.OAK_LOG));board.addPassenger(input);
            if(scenario==5){input.addScoreboardTag("farmstead_feast.board_stack");input.setItemStack(new ItemStack(Material.OAK_LOG,3));}
            ItemStack tool=scenario==0?items.get("cnk:iron_knife").clone():new ItemStack(scenario==2?Material.STICK:Material.DIAMOND_AXE);tool.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Dispenser tool"));inventory.clear();inventory.setItem(4,tool);
            if(scenario==3)denyDispense=true;
            try{nativeDispenser.dispenseFrom(level,level.getBlockState(pos),pos);}finally{denyDispense=false;}
            boolean success=scenario==0||scenario==1||scenario==4||scenario==5;
            check(input.isValid()==(!success||scenario==5),"Native dispenser processes only matching unprotected board recipes: "+scenario);
            if(scenario==5)check(input.getItemStack().getAmount()==2,"Dispenser consumes one physical unit from a stacked board");
            var result=inventory.getItem(4);check(result!=null&&result.getAmount()==1,"Board never ejects or duplicates dispenser tools");
            check(result.getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME).equals(tool.getData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME)),"Automated cutting retains tool name");
            check(result.getDataOrDefault(io.papermc.paper.datacomponent.DataComponentTypes.DAMAGE,0)==(success?1:0),"Dispenser wears the selected native tool exactly once on success");
            if(input.isValid())input.remove();for(var entity:world.getNearbyEntities(board.getLocation(),2,2,2))if(entity instanceof Item)entity.remove();
        }
        inventory.clear();inventory.setItem(0,new ItemStack(Material.STICK,3));nativeDispenser.dispenseFrom(level,level.getBlockState(pos),pos);check(inventory.getItem(0).getAmount()==3,"Empty cutting board retains dispensed items");
        var boardPos=new net.minecraft.core.BlockPos(target.getX(),target.getY(),target.getZ());var endpoint=net.minecraft.world.level.block.entity.HopperBlockEntity.getContainerAt(level,boardPos);check(endpoint!=null&&endpoint.getContainerSize()==1,"Native hoppers discover canonical board's single slot");
        var above=target.getRelative(BlockFace.UP);above.setType(Material.HOPPER,false);var abovePos=boardPos.above();var top=(net.minecraft.world.level.block.entity.HopperBlockEntity)level.getBlockEntity(abovePos);top.setItem(0,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.OAK_LOG,3));top.setCooldown(0);denyBoardTransfer=true;try{net.minecraft.world.level.block.entity.HopperBlockEntity.pushItemsTick(level,abovePos,level.getBlockState(abovePos),top);}finally{denyBoardTransfer=false;}check(endpoint.isEmpty()&&top.getItem(0).getCount()==3,"Native hopper insertion cancellation preserves input and empty board");top.setCooldown(0);net.minecraft.world.level.block.entity.HopperBlockEntity.pushItemsTick(level,abovePos,level.getBlockState(abovePos),top);check(endpoint.getItem(0).getCount()==1&&top.getItem(0).getCount()==2,"Actual native hopper inserts exactly one item into board");above.setType(Material.AIR,false);
        var named=new ItemStack(Material.OAK_LOG,1);named.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Hopper ingredients"));endpoint.setItem(0,org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(named));
        var below=target.getRelative(BlockFace.DOWN);below.setType(Material.HOPPER,false);var belowPos=boardPos.below();var hopper=(net.minecraft.world.level.block.entity.HopperBlockEntity)level.getBlockEntity(belowPos);
        denyBoardTransfer=true;try{net.minecraft.world.level.block.entity.HopperBlockEntity.suckInItems(level,hopper);}finally{denyBoardTransfer=false;}
        check(endpoint.getItem(0).getCount()==1&&hopper.isEmpty(),"Native hopper protection rejects extraction and preserves all stored items");
        check(net.minecraft.world.level.block.entity.HopperBlockEntity.suckInItems(level,hopper),"Actual hopper extracts from canonical board");check(endpoint.isEmpty()&&hopper.getItem(0).getCount()==1,"Hopper extraction conserves exact quantities");check(org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(hopper.getItem(0)).isSimilar(named),"Hopper extraction preserves item metadata");
        endpoint.setItem(0,org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(named));var stored=board.getPassengers().stream().filter(e->e instanceof org.bukkit.entity.ItemDisplay&&e.getScoreboardTags().contains("cnk.cutting_board_item")).map(e->(org.bukkit.entity.ItemDisplay)e).findFirst().orElseThrow();check(stored.getItemStack().getAmount()==1,"Authoritative board display saves hopper inventory");
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(),"execute as "+stored.getUniqueId()+" at @s run function cnk:cutting_board/item/remove");check(!stored.isValid(),"Manual removal clears the stored stack");check(world.getNearbyEntities(board.getLocation(),2,2,2).stream().filter(e->e instanceof Item).map(e->((Item)e).getItemStack()).anyMatch(s->s.isSimilar(named)&&s.getAmount()==1),"Manual removal returns the full named hopper stack");
        for(var entity:world.getNearbyEntities(board.getLocation(),2,2,2))if(entity instanceof Item)entity.remove();
        var legacy=world.spawn(board.getLocation(),org.bukkit.entity.ItemDisplay.class);legacy.addScoreboardTag("cnk.cutting_board_item");legacy.setItemStack(named.asQuantity(32));board.addPassenger(legacy);server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(),"execute as "+board.getUniqueId()+" at @s run function cnk:cutting_board/break/break");check(world.getNearbyEntities(board.getLocation(),2,2,2).stream().filter(e->e instanceof Item).map(e->((Item)e).getItemStack()).filter(s->s.isSimilar(named)).mapToInt(ItemStack::getAmount).sum()==1,"Breaking a legacy copied-count board returns only the one physical named input");
        below.setType(Material.STONE,false);board.remove();check(endpoint.isEmpty(),"Removed board cannot expose a ghost hopper inventory");nativeDispenser.dispenseFrom(level,level.getBlockState(pos),pos);check(inventory.getItem(0).getAmount()==2,"Ordinary dispenser behavior is retained away from a cutting board");inventory.clear();dispenser.setType(Material.AIR,false);
    }
    void milkRecoveryChecks(JsonObject manifest){
        var world=Bukkit.getWorlds().getFirst();
        JsonObject row=null;for(var value:manifest.getAsJsonArray("recipes"))if(value.getAsJsonObject().get("source_recipe").getAsString().equals("farmersdelight:milk_bucket_from_bottles"))row=value.getAsJsonObject();
        check(row!=null,"Milk recovery route exists");
        var input=matrix(row,-1,"");
        for(int i=1;i<=4;i++)input[i].setAmount(3);
        var result=Bukkit.craftItemResult(input,world);var remaining=result.getResultingMatrix();
        check(result.getResult().getType()==Material.MILK_BUCKET,"Milk recovery fills one bucket");
        check(remaining[0]==null||remaining[0].isEmpty(),"Milk recovery consumes the empty bucket");
        for(int i=1;i<=4;i++)check(remaining[i].isSimilar(items.get("cnk:milk_bottle"))&&remaining[i].getAmount()==2,"Milk recovery preserves surplus filled bottles");
        check(result.getOverflowItems().stream().filter(s->s.getType()==Material.GLASS_BOTTLE).mapToInt(ItemStack::getAmount).sum()==4,"Four glass bottles survive when occupied input slots retain surplus milk");
        for(int count:new int[]{3,5}){
            var invalid=new ItemStack[9];invalid[0]=new ItemStack(Material.BUCKET);for(int i=1;i<=count;i++)invalid[i]=items.get("cnk:milk_bottle").clone();
            check(Bukkit.getCraftingRecipe(invalid,world)==null,"Milk recovery requires exactly four occupied milk slots: "+count);
        }
        var invalid=matrix(row,-1,"");invalid[0]=new ItemStack(Material.WATER_BUCKET);check(Bukkit.getCraftingRecipe(invalid,world)==null,"Milk recovery rejects an already filled bucket");
        invalid=matrix(row,-1,"");invalid[1]=new ItemStack(items.get("cnk:milk_bottle").getType());check(Bukkit.getCraftingRecipe(invalid,world)==null,"Milk recovery rejects plain carrier items");
    }
    void doughChecks(JsonObject manifest){
        var world=Bukkit.getWorlds().getFirst();var level=((org.bukkit.craftbukkit.CraftWorld)world).getHandle();
        for(var value:manifest.getAsJsonArray("recipes")){
            var row=value.getAsJsonObject();if(!row.has("keep_water")||!row.get("keep_water").getAsBoolean())continue;
            if(!row.get("canonical_output").getAsString().equals("cnk:dough")){
                var grid=matrix(row,-1,"");var water=Arrays.stream(grid).filter(Objects::nonNull).filter(stack->stack.getType()==Material.WATER_BUCKET).findFirst().orElseThrow();
                water.setData(io.papermc.paper.datacomponent.DataComponentTypes.CUSTOM_NAME,net.kyori.adventure.text.Component.text("Preserved Water"));var original=water.clone();
                for(var stack:grid)if(stack!=null&&stack.getType()!=Material.WATER_BUCKET)stack.setAmount(3);
                for(int n=0;n<3;n++){
                    var result=Bukkit.craftItemResult(grid,world);check(result.getResult().isSimilar(items.get(row.get("canonical_output").getAsString()))&&result.getResult().getAmount()==3,"Sweet potato dough preserves exact source yield");grid=result.getResultingMatrix();
                    check(Arrays.stream(grid).filter(Objects::nonNull).anyMatch(original::equals),"Sweet potato dough returns its named filled bucket unchanged");
                }
                check(Arrays.stream(grid).filter(Objects::nonNull).filter(stack->!stack.isEmpty()).count()==1,"Sweet potato dough consumes only its three food units per craft");
                var invalid=matrix(row,-1,"");for(int n=0;n<invalid.length;n++)if(invalid[n]!=null&&invalid[n].getType()==Material.WATER_BUCKET)invalid[n]=new ItemStack(Material.LAVA_BUCKET);
                check(Bukkit.getCraftingRecipe(invalid,world)==null,"Sweet potato dough rejects lava");
                continue;
            }
            var matrix=matrix(row,-1,"");matrix[0].setAmount(3);
            for(int i=1;i<matrix.length;i++)if(matrix[i]!=null){var meta=matrix[i].getItemMeta();meta.customName(net.kyori.adventure.text.Component.text("Water "+i));matrix[i].setItemMeta(meta);}
            var original=Arrays.stream(matrix).map(item->item==null?null:item.clone()).toArray(ItemStack[]::new);
            for(int iteration=0;iteration<3;iteration++){
                var result=Bukkit.craftItemResult(matrix,world);check(result.getResult().isSimilar(items.get("cnk:dough"))&&result.getResult().getAmount()==1,"Water dough crafts one canonical dough each time "+row.get("recipe"));matrix=result.getResultingMatrix();
                for(int i=1;i<matrix.length;i++)if(original[i]!=null)check(original[i].equals(matrix[i]),"Every named water bucket remains exactly unchanged "+row.get("recipe")+" slot="+i);
            }
            check(matrix[0]==null||matrix[0].isEmpty(),"Repeated dough crafting consumes three wheat units");
            var invalid=matrix(row,-1,"");invalid[1]=new ItemStack(Material.LAVA_BUCKET);check(Bukkit.getCraftingRecipe(invalid,world)==null,"Dough rejects non-water bucket "+row.get("recipe"));
        }
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();
        var key=net.minecraft.resources.ResourceKey.<net.minecraft.world.item.crafting.Recipe<?>>create(net.minecraft.core.registries.Registries.RECIPE,net.minecraft.resources.Identifier.parse("farmstead_feast:paper/wheat_dough_from_water/1"));
        var recipe=(net.minecraft.world.item.crafting.CraftingRecipe)server.getRecipeManager().byKey(key).orElseThrow().value();
        var input=net.minecraft.world.item.crafting.CraftingInput.of(2,2,List.of(new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.WHEAT),net.minecraft.world.item.ItemStack.EMPTY,net.minecraft.world.item.ItemStack.EMPTY,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.WATER_BUCKET)));
        check(recipe.matches(input,level),"Water dough works in player 2x2 crafting grid");
        check(recipe.getRemainingItems(input).get(3).is(net.minecraft.world.item.Items.WATER_BUCKET),"Player 2x2 grid retains the filled bucket");
        var extra=new ItemStack[9];extra[0]=new ItemStack(Material.WHEAT);extra[1]=new ItemStack(Material.WHEAT);extra[2]=new ItemStack(Material.WATER_BUCKET);check(Bukkit.getCraftingRecipe(extra,world)==null,"Dough rejects a second occupied wheat slot");
    }
    void asyncGenerationCheck(){
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");Object generation;JsonObject definition;java.lang.reflect.Method patch;
        try{generation=field(plugin,"wildGeneration");definition=((JsonObject)field(generation,"configured")).getAsJsonObject("patch_wild_cabbages");patch=generation.getClass().getDeclaredMethod("patch",org.bukkit.generator.LimitedRegion.class,JsonObject.class,net.minecraft.core.BlockPos.class,Random.class);patch.setAccessible(true);}catch(ReflectiveOperationException error){throw new IllegalStateException(error);}
        var world=Bukkit.createWorld(new WorldCreator("ff_generation_"+System.nanoTime()).seed(42).type(WorldType.FLAT).generateStructures(false).generatorSettings("{\"layers\":[{\"block\":\"minecraft:bedrock\",\"height\":1},{\"block\":\"minecraft:sand\",\"height\":2}],\"biome\":\"minecraft:beach\"}"));
        check(world!=null,"Isolated native generation world created");world.setAutoSave(false);var attempts=new java.util.concurrent.atomic.AtomicInteger();
        var forced=new org.bukkit.generator.BlockPopulator(){@Override public void populate(org.bukkit.generator.WorldInfo info,Random random,int x,int z,org.bukkit.generator.LimitedRegion region){
            var at=new net.minecraft.core.BlockPos((x<<4)+8,((org.bukkit.craftbukkit.generator.CraftLimitedRegion)region).getHandle().getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING,(x<<4)+8,(z<<4)+8),(z<<4)+8);
            try{attempts.addAndGet((int)patch.invoke(generation,region,definition,at,random));}catch(ReflectiveOperationException error){throw new IllegalStateException("Source patch failed during actual asynchronous population",error);}
        }};
        world.getPopulators().add(forced);
        world.getChunkAtAsync(8,8,true).whenComplete((chunk,error)->Bukkit.getScheduler().runTask(this,()->guarded(()->{
            if(error!=null)throw new IllegalStateException("Asynchronous source generation failed",error);
            check(attempts.get()>0,"Production patch executes in actual bounded asynchronous population");var key=new NamespacedKey(plugin,"crate_kind");
            var roots=Arrays.stream(chunk.getEntities()).filter(e->e instanceof org.bukkit.entity.ItemDisplay&&"wild_cabbages".equals(e.getPersistentDataContainer().get(key,org.bukkit.persistence.PersistentDataType.STRING))).toList();
            check(!roots.isEmpty(),"Generated primary plants survive ProtoChunk entity serialization and loading");
            for(var root:roots){check(root.getLocation().getBlock().getType()==Material.POPPY,"Generated native flower backing survives on source sand ground");check(((org.bukkit.entity.ItemDisplay)root).getItemStack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL).asString().startsWith("farmstead_feast:"),"Generated source model survives chunk loading");}
            world.getPopulators().remove(forced);chunk.setForceLoaded(true);world.setGameRule(GameRule.RANDOM_TICK_SPEED,65536);var soil=world.getBlockAt((8<<4)+8,65,(8<<4)+8);
            try{var blocks=field(plugin,"crates");var create=blocks.getClass().getDeclaredMethod("create",Block.class,String.class,ItemStack.class,BlockFace.class,boolean.class);create.setAccessible(true);var get=plugin.getClass().getDeclaredMethod("item",String.class);get.setAccessible(true);create.invoke(blocks,soil,"organic_compost",get.invoke(plugin,"farmstead_feast:organic_compost"),BlockFace.UP,false);}catch(ReflectiveOperationException failure){throw new IllegalStateException(failure);}
            checkSoilTicks(world,chunk,soil,0);
        })));
    }
    void checkSoilTicks(World world,Chunk chunk,Block soil,int attempts){
        Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{
            if(soil.getType()!=Material.DIRT){check(attempts<200,"Owned soil random ticks run in real entity-ticking chunks");checkSoilTicks(world,chunk,soil,attempts+1);return;}
            check(true,"Actual world scheduler advances compost through all eight source stages");world.setGameRule(GameRule.RANDOM_TICK_SPEED,3);
            try{var board=world.spawn(new Location(world,chunk.getX()*16+15.5,65,chunk.getZ()*16+15.5),org.bukkit.entity.ItemDisplay.class);board.addScoreboardTag("cnk.cutting_board");var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var boards=field(plugin,"cuttingBoards");var track=boards.getClass().getDeclaredMethod("track",org.bukkit.entity.ItemDisplay.class);track.setAccessible(true);track.invoke(boards,board);
            check(((Map<?,?>)field(boards,"containers")).containsKey(board.getUniqueId()),"Chunk-corner cutting board has a live endpoint and virtual comparator before unload");
            }catch(ReflectiveOperationException failure){throw new IllegalStateException(failure);}
            chunk.setForceLoaded(false);generationDone=true;check(Bukkit.unloadWorld(world,true),"World unload removes chunk-corner boards without neighbor ticket reentrancy");
        }),1);
    }
    void finish(){
        if(!failed){check(generationDone,"Actual asynchronous generation validation completed before success");check(comparatorDelayDone,"Actual comparator delay validation completed before success");check(boardLifecycleDone,"Deferred board lifecycle validation completed before success");}
        try{
            JsonObject result=new JsonObject();result.addProperty("status",failed?"failed":"passed");result.addProperty("checks",checks);
            JsonArray sources=new JsonArray();for(String source:validatedRecipes)sources.add(source);result.add("validated_source_recipes",sources);
            var features=new JsonArray();if(!failed&&generationDone){features.add("farmstead_feast:wild_patch_generation");features.add("farmstead_feast:soil_random_ticks");features.add("farmstead_feast:village_structures_and_crops");}result.add("validated_features",features);
            java.nio.file.Files.writeString(getDataFolder().toPath().toAbsolutePath().getParent().getParent().resolve("paper-tests.json"),result.toString());
        }catch(IOException error){throw new UncheckedIOException(error);}
        getLogger().info("FF_PAPER_COMPLETE "+(failed?"failed":"passed")+" "+checks);Bukkit.shutdown();
    }
}


