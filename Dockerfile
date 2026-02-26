# Build stage
FROM mcr.microsoft.com/dotnet/sdk:9.0 AS build
WORKDIR /src

# Copy solution and project files
COPY DocumentExtractionMVP.sln .
COPY Core/Core.csproj ./Core/
COPY Server/Server.csproj ./Server/
COPY Tests/Tests.csproj ./Tests/

# Restore dependencies
RUN dotnet restore

# Copy source code
COPY Core ./Core
COPY Server ./Server
COPY Tests ./Tests

# Build and publish
RUN dotnet publish Server/Server.csproj -c Release -o /app/publish --no-restore

# Runtime stage
FROM mcr.microsoft.com/dotnet/aspnet:9.0 AS final
WORKDIR /app

# Create uploads directory
RUN mkdir -p uploads

# Copy published app
COPY --from=build /app/publish .

# Expose port
EXPOSE 80
EXPOSE 443

# Set environment variables
ENV ASPNETCORE_URLS=http://+:80
ENV ASPNETCORE_ENVIRONMENT=Production

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:80/health || exit 1

# Entry point
ENTRYPOINT ["dotnet", "Server.dll"]
