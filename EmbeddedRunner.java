import java.nio.file.Path;
import java.util.*;
import java.io.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.neo4j.dbms.api.*;
import org.neo4j.graphdb.*;

/** Local embedded Community database: runs the real Cypher and installed GDS plugin. */
public class EmbeddedRunner {
 public static void main(String[] args) throws Exception {
  ObjectMapper json=new ObjectMapper();
  DatabaseManagementService dbms=new DatabaseManagementServiceBuilder(Path.of(args[0]))
   .loadPropertiesFromFile(Path.of(args[0],"conf","neo4j.conf")).build();
  Runtime.getRuntime().addShutdownHook(new Thread(dbms::shutdown));
  GraphDatabaseService db=dbms.database("neo4j");
  BufferedReader in=new BufferedReader(new InputStreamReader(System.in,java.nio.charset.StandardCharsets.UTF_8));
  String line;
  while((line=in.readLine())!=null) {
   if(line.equals("STOP")) break;
   try {
    Map request=json.readValue(line,Map.class);
    List<Map<String,Object>> rows=db.executeTransactionally((String)request.get("query"),(Map)request.get("parameters"),r->{
     List<Map<String,Object>> result=new ArrayList<>(); while(r.hasNext()) result.add(r.next()); return result;
    });
    System.out.println("RESULT:"+json.writeValueAsString(Map.of("rows",rows)));
   } catch(Throwable e) {System.out.println("RESULT:"+json.writeValueAsString(Map.of("error",e.toString())));}
   System.out.flush();
  }
  dbms.shutdown();
 }
}
